from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from nfl_analyzer.core.database import get_db
from nfl_analyzer.models import Player, PlayerStatistics

router = APIRouter()


@router.get("/")
async def list_players(
    team_id: Optional[int] = Query(None, description="Filter by team ID"),
    position: Optional[str] = Query(None, description="Filter by position"),
    limit: int = Query(100, le=500, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """List players with optional filters."""
    query = select(Player)
    
    if team_id:
        query = query.where(Player.team_id == team_id)
    if position:
        query = query.where(Player.position == position.upper())
    
    query = query.limit(limit).offset(offset)
    
    result = await db.execute(query)
    players = result.scalars().all()
    
    return [
        {
            "id": player.id,
            "name": player.full_name,
            "position": player.position,
            "jersey_number": player.jersey_number,
            "team": {
                "id": player.team.id,
                "code": player.team.code,
                "name": player.team.name,
            } if player.team else None,
            "height": player.height_formatted,
            "weight": player.weight_lbs,
            "age": player.age,
        }
        for player in players
    ]


@router.get("/{player_id}")
async def get_player(
    player_id: int,
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Get player details by ID."""
    query = select(Player).where(Player.id == player_id)
    result = await db.execute(query)
    player = result.scalar_one_or_none()
    
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    
    return {
        "id": player.id,
        "name": player.full_name,
        "first_name": player.first_name,
        "last_name": player.last_name,
        "position": player.position,
        "jersey_number": player.jersey_number,
        "team": {
            "id": player.team.id,
            "code": player.team.code,
            "name": player.team.name,
        } if player.team else None,
        "physical": {
            "height": player.height_formatted,
            "weight_lbs": player.weight_lbs,
            "age": player.age,
        },
        "biographical": {
            "birth_date": player.birth_date.isoformat() if player.birth_date else None,
            "birth_place": player.birth_place,
            "college": player.college,
        },
        "draft": {
            "year": player.draft_year,
            "round": player.draft_round,
            "pick": player.draft_pick,
        },
        "status": {
            "status": player.status,
            "injury_status": player.injury_status,
            "injury_date": player.injury_date.isoformat() if player.injury_date else None,
        },
    }


@router.get("/{player_id}/stats")
async def get_player_stats(
    player_id: int,
    season: int = Query(..., description="Season year"),
    week: Optional[int] = Query(None, description="Week number"),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Get player statistics."""
    # Get player first
    player_query = select(Player).where(Player.id == player_id)
    result = await db.execute(player_query)
    player = result.scalar_one_or_none()
    
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    
    # Get statistics
    stats_query = select(PlayerStatistics).where(
        PlayerStatistics.player_id == player_id,
        PlayerStatistics.season == season,
    )
    
    if week is not None:
        stats_query = stats_query.where(PlayerStatistics.week == week)
    
    result = await db.execute(stats_query)
    stats = result.scalars().all()
    
    if not stats:
        raise HTTPException(status_code=404, detail="Statistics not found")
    
    # Format statistics based on position
    formatted_stats = []
    for stat in stats:
        stat_dict = {
            "season": stat.season,
            "week": stat.week,
            "stat_type": stat.stat_type,
        }
        
        # Add position-specific stats
        if player.position in ["QB"]:
            stat_dict["passing"] = {
                "attempts": stat.pass_attempts,
                "completions": stat.pass_completions,
                "yards": stat.passing_yards,
                "touchdowns": stat.passing_tds,
                "interceptions": stat.interceptions_thrown,
                "rating": stat.passer_rating,
            }
        
        if player.position in ["RB", "FB", "QB"]:
            stat_dict["rushing"] = {
                "attempts": stat.rush_attempts,
                "yards": stat.rushing_yards,
                "touchdowns": stat.rushing_tds,
                "fumbles": stat.fumbles,
            }
        
        if player.position in ["WR", "TE", "RB"]:
            stat_dict["receiving"] = {
                "targets": stat.targets,
                "receptions": stat.receptions,
                "yards": stat.receiving_yards,
                "touchdowns": stat.receiving_tds,
            }
        
        formatted_stats.append(stat_dict)
    
    return {
        "player": {
            "id": player.id,
            "name": player.full_name,
            "position": player.position,
        },
        "statistics": formatted_stats,
    }