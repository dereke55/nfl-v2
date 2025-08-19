"""URL management endpoints."""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from nfl_analyzer.core.database import get_db
from nfl_analyzer.models.fetcher import FetchURL, FetchStatus, FetchType


router = APIRouter(prefix="/api/v1/urls", tags=["urls"])


class URLResponse(BaseModel):
    """URL response model."""
    id: int
    url: str
    fetch_type: str
    status: str
    priority: int
    depth: int
    retry_count: int
    parent_url: Optional[str]
    error_message: Optional[str]
    created_at: str
    updated_at: str
    fetched_at: Optional[str] = None


class URLListResponse(BaseModel):
    """Paginated URL list response."""
    items: List[URLResponse]
    total: int
    page: int
    per_page: int


@router.get("/all", response_model=URLListResponse)
async def get_all_urls(
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=100),
    status: Optional[FetchStatus] = None,
    fetch_type: Optional[FetchType] = None,
    sort_by: str = Query("updated_at", regex="^(created_at|updated_at|priority|depth|retry_count)$"),
    order: str = Query("desc", regex="^(asc|desc)$"),
) -> URLListResponse:
    """Get all URLs with pagination and filtering."""
    
    # Build query
    query = select(FetchURL)
    
    # Apply filters
    if status:
        query = query.where(FetchURL.status == status)
    if fetch_type:
        query = query.where(FetchURL.fetch_type == fetch_type)
    
    # Get total count
    count_query = select(func.count()).select_from(FetchURL)
    if status:
        count_query = count_query.where(FetchURL.status == status)
    if fetch_type:
        count_query = count_query.where(FetchURL.fetch_type == fetch_type)
    
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Apply sorting
    sort_column = getattr(FetchURL, sort_by)
    if order == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())
    
    # Apply pagination
    offset = (page - 1) * per_page
    query = query.offset(offset).limit(per_page)
    
    # Execute query
    result = await db.execute(query)
    urls = result.scalars().all()
    
    # Convert to response format
    items = []
    for url in urls:
        items.append(URLResponse(
            id=url.id,
            url=url.url,
            fetch_type=url.fetch_type.value if hasattr(url.fetch_type, 'value') else url.fetch_type,
            status=url.status.value if hasattr(url.status, 'value') else url.status,
            priority=url.priority,
            depth=url.depth,
            retry_count=url.retry_count,
            parent_url=url.parent_url.url if url.parent_url else None,
            error_message=url.error_message,
            created_at=url.created_at.isoformat() if url.created_at else "",
            updated_at=url.updated_at.isoformat() if url.updated_at else "",
            fetched_at=url.fetched_at.isoformat() if url.fetched_at else None,
        ))
    
    return URLListResponse(
        items=items,
        total=total or 0,
        page=page,
        per_page=per_page
    )


@router.delete("/{url_id}")
async def delete_url(
    url_id: int,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """Delete a URL permanently."""
    
    # Check if URL exists
    result = await db.execute(
        select(FetchURL).where(FetchURL.id == url_id)
    )
    url = result.scalar_one_or_none()
    
    if not url:
        raise HTTPException(status_code=404, detail="URL not found")
    
    # Delete the URL
    await db.execute(
        delete(FetchURL).where(FetchURL.id == url_id)
    )
    await db.commit()
    
    return {"message": "URL deleted successfully"}


@router.post("/add-by-id")
async def add_url_to_queue_by_id(
    request: Dict[str, int],
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Add an existing URL back to the queue by ID."""
    
    url_id = request.get("url_id")
    if not url_id:
        raise HTTPException(status_code=400, detail="url_id is required")
    
    # Get the URL
    result = await db.execute(
        select(FetchURL).where(FetchURL.id == url_id)
    )
    url = result.scalar_one_or_none()
    
    if not url:
        raise HTTPException(status_code=404, detail="URL not found")
    
    # Update status to pending to add back to queue
    url.status = FetchStatus.PENDING
    url.retry_count = 0
    url.error_message = None
    
    await db.commit()
    
    return {
        "message": "URL added to queue",
        "url_id": url_id,
        "url": url.url
    }


@router.post("/bulk-delete")
async def bulk_delete_urls(
    url_ids: List[int],
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Delete multiple URLs."""
    
    if not url_ids:
        raise HTTPException(status_code=400, detail="No URL IDs provided")
    
    # Delete URLs
    result = await db.execute(
        delete(FetchURL).where(FetchURL.id.in_(url_ids))
    )
    
    await db.commit()
    
    return {
        "message": f"Deleted {result.rowcount} URLs",
        "deleted_count": result.rowcount
    }


@router.post("/bulk-update-status")
async def bulk_update_status(
    request: Dict[str, Any],
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Update status for multiple URLs."""
    
    url_ids = request.get("url_ids", [])
    new_status = request.get("status")
    
    if not url_ids:
        raise HTTPException(status_code=400, detail="No URL IDs provided")
    
    if not new_status:
        raise HTTPException(status_code=400, detail="New status is required")
    
    # Validate status
    try:
        status = FetchStatus(new_status)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid status: {new_status}")
    
    # Update URLs
    result = await db.execute(
        select(FetchURL).where(FetchURL.id.in_(url_ids))
    )
    urls = result.scalars().all()
    
    for url in urls:
        url.status = status
    
    await db.commit()
    
    return {
        "message": f"Updated {len(urls)} URLs",
        "updated_count": len(urls),
        "new_status": status.value
    }