"""Statistics API endpoints for dashboard and reporting."""

from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from nfl_analyzer.core.database import get_db
from nfl_analyzer.models import Team, Player, Game, TeamStatistics, PlayerStatistics

router = APIRouter()


@router.get("/overview")
async def get_stats_overview(
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Get overview statistics for the dashboard."""
    
    # Count teams
    teams_result = await db.execute(select(func.count(Team.id)))
    total_teams = teams_result.scalar() or 0
    
    # Count players
    players_result = await db.execute(select(func.count(Player.id)))
    total_players = players_result.scalar() or 0
    
    # Count games
    games_result = await db.execute(select(func.count(Game.id)))
    total_games = games_result.scalar() or 0
    
    # Get recent games count (last 7 days)
    recent_date = datetime.now() - timedelta(days=7)
    recent_games_result = await db.execute(
        select(func.count(Game.id)).where(Game.created_at >= recent_date)
    )
    recent_games = recent_games_result.scalar() or 0
    
    # Get fetch queue size (check if queue module is available)
    try:
        from nfl_analyzer.api.endpoints.queue import queue_items
        fetch_queue_size = len([item for item in queue_items.values() if item.status == "pending"])
    except ImportError:
        fetch_queue_size = 0
    
    # Get database health status
    try:
        await db.execute(select(1))
        db_status = "connected"
    except:
        db_status = "disconnected"
    
    return {
        "totalTeams": total_teams,
        "totalPlayers": total_players,
        "totalGames": total_games,
        "recentGames": recent_games,
        "fetchQueueSize": fetch_queue_size,
        "databaseStatus": db_status,
        "lastUpdated": datetime.now().isoformat(),
    }


@router.get("/activity")
async def get_activity_stats(
    hours: int = Query(24, description="Number of hours to look back"),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Get activity statistics for the specified time period."""
    
    # For demo purposes, return sample data
    # In production, this would query actual fetch activity
    hourly_stats = []
    current_hour = datetime.now().hour
    
    for i in range(min(hours, 6)):  # Show last 6 data points
        hour = (current_hour - (i * 4)) % 24
        hourly_stats.insert(0, {
            "time": f"{hour:02d}:00",
            "games": 10 + (i * 5),  # Sample data
        })
    
    return {
        "hours": hours,
        "data": hourly_stats,
    }


@router.get("/health")
async def get_system_health(
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Get system health metrics."""
    
    health_checks = []
    
    # Check database
    try:
        await db.execute(select(1))
        health_checks.append({
            "component": "Database",
            "status": "operational",
            "message": "Connected",
        })
    except Exception as e:
        health_checks.append({
            "component": "Database",
            "status": "error",
            "message": str(e),
        })
    
    # Check API (always operational if we got here)
    health_checks.append({
        "component": "API Server",
        "status": "operational",
        "message": "Running",
    })
    
    # Check data freshness
    latest_game = await db.execute(
        select(Game.created_at).order_by(Game.created_at.desc()).limit(1)
    )
    latest = latest_game.scalar()
    
    if latest:
        age = datetime.now() - latest
        if age.days > 7:
            health_checks.append({
                "component": "Data Freshness",
                "status": "warning",
                "message": f"Data is {age.days} days old",
            })
        else:
            health_checks.append({
                "component": "Data Freshness",
                "status": "operational",
                "message": f"Updated {age.days} days ago",
            })
    else:
        health_checks.append({
            "component": "Data Freshness",
            "status": "error",
            "message": "No data found",
        })
    
    # Overall status
    statuses = [check["status"] for check in health_checks]
    if "error" in statuses:
        overall = "error"
    elif "warning" in statuses:
        overall = "warning"
    else:
        overall = "operational"
    
    return {
        "overall": overall,
        "checks": health_checks,
        "timestamp": datetime.now().isoformat(),
    }


@router.get("/recent-activity")
async def get_recent_activity(
    limit: int = Query(10, description="Number of activities to return"),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Get recent system activity."""
    
    activities = []
    
    # Get recently added teams
    recent_teams = await db.execute(
        select(Team).order_by(Team.created_at.desc()).limit(5)
    )
    for team in recent_teams.scalars():
        activities.append({
            "type": "success",
            "message": f"Team '{team.name}' added",
            "timestamp": team.created_at.isoformat() if team.created_at else None,
            "category": "data",
        })
    
    # Get recently added players
    recent_players = await db.execute(
        select(Player).order_by(Player.created_at.desc()).limit(5)
    )
    for player in recent_players.scalars():
        activities.append({
            "type": "success",
            "message": f"Player '{player.name}' added",
            "timestamp": player.created_at.isoformat() if player.created_at else None,
            "category": "data",
        })
    
    # Get recently added games
    recent_games = await db.execute(
        select(Game).order_by(Game.created_at.desc()).limit(5)
    )
    for game in recent_games.scalars():
        activities.append({
            "type": "info",
            "message": f"Game added: Week {game.week}, Season {game.season}",
            "timestamp": game.created_at.isoformat() if game.created_at else None,
            "category": "data",
        })
    
    # Sort by timestamp and limit
    activities.sort(key=lambda x: x["timestamp"] or "", reverse=True)
    activities = activities[:limit]
    
    # If no activities, return some defaults
    if not activities:
        activities = [
            {
                "type": "info",
                "message": "System initialized",
                "timestamp": datetime.now().isoformat(),
                "category": "system",
            },
            {
                "type": "success",
                "message": "Database connected",
                "timestamp": datetime.now().isoformat(),
                "category": "system",
            },
        ]
    
    return activities


@router.get("/summary/{entity_type}")
async def get_entity_summary(
    entity_type: str,
    season: Optional[int] = Query(None, description="Filter by season"),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Get summary statistics for a specific entity type."""
    
    if entity_type == "teams":
        # Get team distribution by conference and division
        teams = await db.execute(select(Team))
        teams_list = teams.scalars().all()
        
        conference_dist = {}
        division_dist = {}
        
        for team in teams_list:
            if team.conference:
                conference_dist[team.conference] = conference_dist.get(team.conference, 0) + 1
            if team.division:
                division_dist[team.division] = division_dist.get(team.division, 0) + 1
        
        return {
            "total": len(teams_list),
            "byConference": conference_dist,
            "byDivision": division_dist,
        }
    
    elif entity_type == "players":
        # Get player distribution by position
        players = await db.execute(select(Player))
        players_list = players.scalars().all()
        
        position_dist = {}
        team_dist = {}
        
        for player in players_list:
            if player.position:
                position_dist[player.position] = position_dist.get(player.position, 0) + 1
            if player.team_id:
                team_dist[str(player.team_id)] = team_dist.get(str(player.team_id), 0) + 1
        
        return {
            "total": len(players_list),
            "byPosition": position_dist,
            "byTeam": team_dist,
        }
    
    elif entity_type == "games":
        # Get game distribution
        query = select(Game)
        if season:
            query = query.where(Game.season == season)
        
        games = await db.execute(query)
        games_list = games.scalars().all()
        
        week_dist = {}
        for game in games_list:
            week_key = f"Week {game.week}"
            week_dist[week_key] = week_dist.get(week_key, 0) + 1
        
        return {
            "total": len(games_list),
            "season": season,
            "byWeek": week_dist,
        }
    
    else:
        return {
            "error": f"Unknown entity type: {entity_type}",
            "validTypes": ["teams", "players", "games"],
        }