from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from nfl_analyzer.core.database import get_db
from nfl_analyzer.models import Game, Team

router = APIRouter()


@router.post("/analyze")
async def analyze_matchup(
    home_team_id: str,
    away_team_id: str,
    season: Optional[int] = Query(None, description="Season to analyze"),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Analyze a specific matchup between two teams."""
    # Get teams
    home_query = select(Team).where(
        or_(Team.id == home_team_id, Team.code == home_team_id.upper())
    )
    away_query = select(Team).where(
        or_(Team.id == away_team_id, Team.code == away_team_id.upper())
    )
    
    home_result = await db.execute(home_query)
    away_result = await db.execute(away_query)
    
    home_team = home_result.scalar_one_or_none()
    away_team = away_result.scalar_one_or_none()
    
    if not home_team or not away_team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    # Get historical matchups
    history_query = select(Game).where(
        or_(
            and_(
                Game.home_team_id == home_team.id,
                Game.away_team_id == away_team.id,
            ),
            and_(
                Game.home_team_id == away_team.id,
                Game.away_team_id == home_team.id,
            ),
        )
    )
    
    if season:
        history_query = history_query.where(Game.season == season)
    
    history_query = history_query.order_by(Game.game_date.desc()).limit(10)
    
    result = await db.execute(history_query)
    games = result.scalars().all()
    
    # Calculate head-to-head stats
    home_wins = 0
    away_wins = 0
    total_games = 0
    
    for game in games:
        if game.is_completed:
            total_games += 1
            winner = game.winner
            if winner:
                if winner.id == home_team.id:
                    home_wins += 1
                elif winner.id == away_team.id:
                    away_wins += 1
    
    return {
        "home_team": {
            "id": home_team.id,
            "code": home_team.code,
            "name": home_team.full_name,
        },
        "away_team": {
            "id": away_team.id,
            "code": away_team.code,
            "name": away_team.full_name,
        },
        "head_to_head": {
            "total_games": total_games,
            "home_wins": home_wins,
            "away_wins": away_wins,
            "ties": total_games - home_wins - away_wins,
        },
        "recent_games": [
            {
                "game_id": game.id,
                "date": game.game_date.isoformat(),
                "home_team": game.home_team.code,
                "away_team": game.away_team.code,
                "home_score": game.home_score,
                "away_score": game.away_score,
                "winner": game.winner.code if game.winner else None,
            }
            for game in games[:5]
        ],
    }


@router.get("/history")
async def get_matchup_history(
    team1_id: str,
    team2_id: str,
    limit: int = Query(10, le=50, description="Maximum number of results"),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Get historical matchups between two teams."""
    # Get teams
    team1_query = select(Team).where(
        or_(Team.id == team1_id, Team.code == team1_id.upper())
    )
    team2_query = select(Team).where(
        or_(Team.id == team2_id, Team.code == team2_id.upper())
    )
    
    team1_result = await db.execute(team1_query)
    team2_result = await db.execute(team2_query)
    
    team1 = team1_result.scalar_one_or_none()
    team2 = team2_result.scalar_one_or_none()
    
    if not team1 or not team2:
        raise HTTPException(status_code=404, detail="Team not found")
    
    # Get games
    games_query = select(Game).where(
        or_(
            and_(
                Game.home_team_id == team1.id,
                Game.away_team_id == team2.id,
            ),
            and_(
                Game.home_team_id == team2.id,
                Game.away_team_id == team1.id,
            ),
        )
    ).order_by(Game.game_date.desc()).limit(limit)
    
    result = await db.execute(games_query)
    games = result.scalars().all()
    
    return [
        {
            "game_id": game.id,
            "season": game.season,
            "week": game.week,
            "date": game.game_date.isoformat(),
            "home_team": {
                "id": game.home_team.id,
                "code": game.home_team.code,
                "name": game.home_team.name,
                "score": game.home_score,
            },
            "away_team": {
                "id": game.away_team.id,
                "code": game.away_team.code,
                "name": game.away_team.name,
                "score": game.away_score,
            },
            "status": game.status,
            "winner": game.winner.code if game.winner else None,
            "total_score": game.total_score,
            "score_differential": game.score_differential,
        }
        for game in games
    ]