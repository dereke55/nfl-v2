from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from nfl_analyzer.core.database import get_db
from nfl_analyzer.models import Team, TeamStatistics

router = APIRouter()


@router.get("/")
async def list_teams(
    conference: Optional[str] = Query(None, description="Filter by conference"),
    division: Optional[str] = Query(None, description="Filter by division"),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """List all teams with optional filters."""
    query = select(Team)
    
    if conference:
        query = query.where(Team.conference == conference.upper())
    if division:
        query = query.where(Team.division == division.upper())
    
    result = await db.execute(query)
    teams = result.scalars().all()
    
    return [
        {
            "id": team.id,
            "code": team.code,
            "name": team.name,
            "city": team.city,
            "conference": team.conference,
            "division": team.division,
            "full_name": team.full_name,
        }
        for team in teams
    ]


@router.get("/{team_id}")
async def get_team(
    team_id: str,
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Get team details by ID or code."""
    # Try to find by ID first
    if team_id.isdigit():
        query = select(Team).where(Team.id == int(team_id))
    else:
        # Try by code
        query = select(Team).where(Team.code == team_id.upper())
    
    result = await db.execute(query)
    team = result.scalar_one_or_none()
    
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    return {
        "id": team.id,
        "code": team.code,
        "name": team.name,
        "city": team.city,
        "conference": team.conference,
        "division": team.division,
        "full_name": team.full_name,
        "established_year": team.established_year,
        "head_coach": team.head_coach,
        "stadium": {
            "name": team.stadium.name if team.stadium else None,
            "city": team.stadium.city if team.stadium else None,
            "capacity": team.stadium.capacity if team.stadium else None,
        } if team.stadium else None,
    }


@router.get("/{team_id}/stats")
async def get_team_stats(
    team_id: str,
    season: int = Query(..., description="Season year"),
    stat_type: str = Query("REGULAR", description="Stat type (REGULAR, PLAYOFF, TOTAL)"),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Get team statistics for a specific season."""
    # Get team first
    if team_id.isdigit():
        team_query = select(Team).where(Team.id == int(team_id))
    else:
        team_query = select(Team).where(Team.code == team_id.upper())
    
    result = await db.execute(team_query)
    team = result.scalar_one_or_none()
    
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    # Get statistics
    stats_query = select(TeamStatistics).where(
        TeamStatistics.team_id == team.id,
        TeamStatistics.season == season,
        TeamStatistics.stat_type == stat_type,
    )
    
    result = await db.execute(stats_query)
    stats = result.scalar_one_or_none()
    
    if not stats:
        raise HTTPException(status_code=404, detail="Statistics not found")
    
    return {
        "team": {
            "id": team.id,
            "code": team.code,
            "name": team.full_name,
        },
        "season": stats.season,
        "stat_type": stats.stat_type,
        "record": {
            "wins": stats.wins,
            "losses": stats.losses,
            "ties": stats.ties,
            "win_pct": stats.win_pct,
        },
        "offense": {
            "points_for": stats.points_for,
            "total_yards": stats.total_yards,
            "passing_yards": stats.passing_yards,
            "rushing_yards": stats.rushing_yards,
            "turnovers": stats.turnovers,
        },
        "defense": {
            "points_against": stats.points_against,
            "yards_allowed": stats.yards_allowed,
            "takeaways": stats.takeaways,
            "sacks": stats.sacks,
        },
    }


@router.get("/{team_id}/roster")
async def get_team_roster(
    team_id: str,
    position: Optional[str] = Query(None, description="Filter by position"),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Get team roster."""
    # Implementation would query players for this team
    return []