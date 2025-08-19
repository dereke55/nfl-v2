"""Admin API endpoints for system management."""

from typing import Any, Dict, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy import text, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from nfl_analyzer.core.database import get_db, db
from nfl_analyzer.models import Team, Player, Game, TeamStatistics, PlayerStatistics, GameStatistics

router = APIRouter()


async def verify_admin_token(
    x_admin_token: Optional[str] = Header(None, alias="X-Admin-Token")
) -> bool:
    """Verify admin access token."""
    # For now, use a simple token. In production, use proper authentication
    ADMIN_TOKEN = "nfl-admin-2024"
    
    if not x_admin_token:
        raise HTTPException(
            status_code=403,
            detail="Missing admin token. Please provide X-Admin-Token header"
        )
    
    if x_admin_token != ADMIN_TOKEN:
        raise HTTPException(
            status_code=403,
            detail=f"Invalid admin token. Token provided: '{x_admin_token[:4]}...'"
        )
    return True


@router.post("/purge-database")
async def purge_database(
    confirm: bool = False,
    admin: bool = Depends(verify_admin_token),
    db_session: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Purge all data from the database.
    
    This will delete ALL data from all tables.
    Requires confirmation flag to be set to true.
    """
    
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Confirmation required. Set 'confirm' to true to proceed."
        )
    
    try:
        # Count records before deletion
        counts_before = {}
        for model, name in [
            (GameStatistics, "game_statistics"),
            (PlayerStatistics, "player_statistics"),
            (TeamStatistics, "team_statistics"),
            (Game, "games"),
            (Player, "players"),
            (Team, "teams"),
        ]:
            result = await db_session.execute(select(func.count(model.id)))
            counts_before[name] = result.scalar() or 0
        
        # Delete all records in order (respecting foreign keys)
        # Start with dependent tables
        await db_session.execute(text("DELETE FROM game_statistics"))
        await db_session.execute(text("DELETE FROM player_statistics"))
        await db_session.execute(text("DELETE FROM team_statistics"))
        await db_session.execute(text("DELETE FROM games"))
        await db_session.execute(text("DELETE FROM players"))
        await db_session.execute(text("DELETE FROM teams"))
        await db_session.execute(text("DELETE FROM stadiums"))
        
        # Commit the transaction
        await db_session.commit()
        
        return {
            "success": True,
            "message": "Database purged successfully",
            "records_deleted": counts_before,
            "timestamp": datetime.now().isoformat(),
        }
        
    except Exception as e:
        await db_session.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to purge database: {str(e)}"
        )


@router.post("/reset-database")
async def reset_database(
    confirm: bool = False,
    admin: bool = Depends(verify_admin_token),
    db_session: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Reset the database by dropping and recreating all tables.
    
    This is more thorough than purge as it recreates the schema.
    """
    
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Confirmation required. Set 'confirm' to true to proceed."
        )
    
    try:
        # Close current session
        await db_session.close()
        
        # Drop and recreate tables
        await db.drop_tables()
        await db.create_tables()
        
        return {
            "success": True,
            "message": "Database reset successfully",
            "timestamp": datetime.now().isoformat(),
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to reset database: {str(e)}"
        )


@router.get("/database-stats")
async def get_database_stats(
    admin: bool = Depends(verify_admin_token),
    db_session: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Get database statistics and table counts."""
    
    stats = {}
    
    # Get counts for each table
    for model, name in [
        (Team, "teams"),
        (Player, "players"),
        (Game, "games"),
        (TeamStatistics, "team_statistics"),
        (PlayerStatistics, "player_statistics"),
        (GameStatistics, "game_statistics"),
    ]:
        result = await db_session.execute(select(func.count(model.id)))
        count = result.scalar() or 0
        
        # Get latest record date
        latest_result = await db_session.execute(
            select(model.created_at).order_by(model.created_at.desc()).limit(1)
        )
        latest = latest_result.scalar()
        
        stats[name] = {
            "count": count,
            "latest_record": latest.isoformat() if latest else None,
        }
    
    # Get database size (SQLite specific)
    try:
        size_result = await db_session.execute(
            text("SELECT page_count * page_size as size FROM pragma_page_count(), pragma_page_size()")
        )
        db_size = size_result.scalar() or 0
        stats["database_size_bytes"] = db_size
        stats["database_size_mb"] = round(db_size / (1024 * 1024), 2)
    except:
        stats["database_size_bytes"] = None
        stats["database_size_mb"] = None
    
    return {
        "tables": stats,
        "timestamp": datetime.now().isoformat(),
    }


@router.post("/seed-sample-data")
async def seed_sample_data(
    admin: bool = Depends(verify_admin_token),
    db_session: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Seed the database with sample data for testing."""
    
    try:
        # Check if data already exists
        teams_count = await db_session.execute(select(func.count(Team.id)))
        if teams_count.scalar() > 0:
            return {
                "success": False,
                "message": "Database already contains data. Purge first if you want to reseed.",
            }
        
        # Create sample teams
        sample_teams = [
            Team(code="KC", name="Chiefs", city="Kansas City", conference="AFC", division="West"),
            Team(code="BUF", name="Bills", city="Buffalo", conference="AFC", division="East"),
            Team(code="SF", name="49ers", city="San Francisco", conference="NFC", division="West"),
            Team(code="PHI", name="Eagles", city="Philadelphia", conference="NFC", division="East"),
            Team(code="DAL", name="Cowboys", city="Dallas", conference="NFC", division="East"),
            Team(code="GB", name="Packers", city="Green Bay", conference="NFC", division="North"),
            Team(code="NE", name="Patriots", city="New England", conference="AFC", division="East"),
            Team(code="BAL", name="Ravens", city="Baltimore", conference="AFC", division="North"),
        ]
        
        for team in sample_teams:
            db_session.add(team)
        
        # Create sample players for each team
        positions = ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB", "K", "P"]
        player_id = 1
        
        await db_session.flush()  # Get team IDs
        
        for team in sample_teams:
            for i, pos in enumerate(positions[:5]):  # 5 players per team for demo
                player = Player(
                    nfl_id=f"player_{player_id}",
                    name=f"Player {player_id}",
                    position=pos,
                    team_id=team.id,
                    jersey_number=i + 1,
                    height_inches=72 + i,
                    weight_lbs=200 + (i * 10),
                    status="ACTIVE",
                )
                db_session.add(player)
                player_id += 1
        
        # Create sample games
        for week in range(1, 5):  # 4 weeks of games
            # KC vs BUF
            game1 = Game(
                nfl_id=f"2024_W{week}_KC_BUF",
                season=2024,
                week=week,
                game_type="REGULAR",
                home_team_id=sample_teams[0].id,  # KC
                away_team_id=sample_teams[1].id,  # BUF
                home_score=24,
                away_score=21,
                game_date=datetime(2024, 9, week * 7, 13, 0),
                status="COMPLETED",
            )
            db_session.add(game1)
            
            # SF vs PHI
            game2 = Game(
                nfl_id=f"2024_W{week}_SF_PHI",
                season=2024,
                week=week,
                game_type="REGULAR",
                home_team_id=sample_teams[2].id,  # SF
                away_team_id=sample_teams[3].id,  # PHI
                home_score=28,
                away_score=24,
                game_date=datetime(2024, 9, week * 7, 16, 25),
                status="COMPLETED",
            )
            db_session.add(game2)
        
        # Create sample team statistics
        for team in sample_teams:
            team_stats = TeamStatistics(
                team_id=team.id,
                season=2024,
                stat_type="REGULAR",
                wins=8,
                losses=4,
                ties=0,
                points_for=324,
                points_against=280,
                total_yards=5200,
                passing_yards=3400,
                rushing_yards=1800,
                turnovers=12,
                takeaways=18,
                sacks=32,
                yards_allowed=4800,
            )
            db_session.add(team_stats)
        
        await db_session.commit()
        
        return {
            "success": True,
            "message": "Sample data seeded successfully",
            "data_created": {
                "teams": len(sample_teams),
                "players": player_id - 1,
                "games": 8,
                "team_statistics": len(sample_teams),
            },
            "timestamp": datetime.now().isoformat(),
        }
        
    except Exception as e:
        await db_session.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to seed sample data: {str(e)}"
        )


@router.get("/system-info")
async def get_system_info(
    admin: bool = Depends(verify_admin_token),
) -> Dict[str, Any]:
    """Get system information and configuration."""
    
    from nfl_analyzer.core import settings
    import sys
    import platform
    
    return {
        "system": {
            "python_version": sys.version,
            "platform": platform.platform(),
            "processor": platform.processor(),
        },
        "configuration": {
            "database_url": settings.database.url.split("///")[-1] if "///" in settings.database.url else "configured",
            "api_host": settings.api.host,
            "api_port": settings.api.port,
            "log_level": settings.logging.level,
            "default_season": settings.analysis.default_season,
        },
        "features": {
            "caching_enabled": False,  # To be implemented
            "rate_limiting_enabled": False,  # To be implemented
            "authentication_enabled": False,  # To be implemented
        },
        "timestamp": datetime.now().isoformat(),
    }