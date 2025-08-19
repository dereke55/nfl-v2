"""Queue management API endpoints."""

from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, func, and_, or_

from ...core.database import get_db
from ...models.fetcher import (
    FetchURL, FetchQueue, FetchStatus, FetchType, 
    FetchHistory, URLPattern
)
from ...services.queue_processor import get_queue_processor

router = APIRouter()

# Queue processing state (in-memory for simplicity)
queue_running = False
queue_task = None
queue_throttle_ms = 1000  # Default 1 second throttle between requests


class QueueItem(BaseModel):
    """Queue item response model."""
    id: int
    url: str
    fetch_type: str
    status: str
    priority: int
    depth: int
    retry_count: int
    parent_url: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    assigned_to: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class QueueStats(BaseModel):
    """Queue statistics response model."""
    total: int
    pending: int
    in_progress: int
    completed: int
    failed: int
    by_fetch_type: Dict[str, int]
    average_depth: float
    average_retry_count: float


class QueueStatusResponse(BaseModel):
    """Queue status response model."""
    running: bool
    total_items: int
    pending_items: int
    in_progress_items: int
    throttle_ms: int = 1000


class AddToQueueRequest(BaseModel):
    """Request to add URL to queue."""
    url: str
    fetch_type: Optional[FetchType] = FetchType.AUTO
    priority: Optional[int] = 0
    parent_url: Optional[str] = None
    headers: Optional[Dict[str, str]] = None
    metadata: Optional[Dict[str, Any]] = None


class UpdateQueueItemRequest(BaseModel):
    """Request to update queue item."""
    fetch_type: Optional[FetchType] = None
    priority: Optional[int] = None
    status: Optional[FetchStatus] = None
    max_retries: Optional[int] = None


class BatchUpdateRequest(BaseModel):
    """Request to batch update queue items."""
    url_ids: List[int]
    fetch_type: Optional[FetchType] = None
    priority: Optional[int] = None
    status: Optional[FetchStatus] = None


@router.get("/", response_model=List[QueueItem])
@router.get("/items", response_model=List[QueueItem])
async def get_queue_items(
    db: AsyncSession = Depends(get_db),
    status: Optional[FetchStatus] = None,
    fetch_type: Optional[FetchType] = None,
    limit: int = Query(100, le=1000),
    offset: int = Query(0, ge=0),
    sort_by: str = Query("priority", regex="^(priority|created_at|depth)$"),
    order: str = Query("desc", regex="^(asc|desc)$")
) -> List[QueueItem]:
    """Get queue items with filtering and sorting."""
    
    query = select(FetchURL, FetchQueue).join(
        FetchQueue, FetchQueue.url_id == FetchURL.id, isouter=True
    )
    
    # Apply filters
    if status:
        query = query.where(FetchURL.status == status)
    else:
        # By default, only show items that are in an active state (not skipped/completed/failed)
        query = query.where(FetchURL.status.in_([
            FetchStatus.PENDING, 
            FetchStatus.IN_PROGRESS, 
            FetchStatus.RETRYING
        ]))
    if fetch_type:
        query = query.where(FetchURL.fetch_type == fetch_type)
    
    # Apply sorting
    if sort_by == "priority":
        order_col = FetchQueue.priority if FetchQueue.priority else FetchURL.priority
    elif sort_by == "created_at":
        order_col = FetchURL.created_at
    else:  # depth
        order_col = FetchURL.depth
    
    if order == "desc":
        query = query.order_by(order_col.desc())
    else:
        query = query.order_by(order_col.asc())
    
    # Apply pagination
    query = query.limit(limit).offset(offset)
    
    result = await db.execute(query)
    items = []
    
    for fetch_url, queue_item in result:
        # Get parent URL if exists
        parent_url = None
        if fetch_url.parent_url_id:
            parent_result = await db.execute(
                select(FetchURL.url).where(FetchURL.id == fetch_url.parent_url_id)
            )
            parent_url = parent_result.scalar_one_or_none()
        
        items.append(QueueItem(
            id=fetch_url.id,
            url=fetch_url.url,
            fetch_type=fetch_url.effective_fetch_type.value,
            status=fetch_url.status.value,
            priority=queue_item.priority if queue_item else fetch_url.priority,
            depth=fetch_url.depth,
            retry_count=fetch_url.retry_count,
            parent_url=parent_url,
            scheduled_at=queue_item.scheduled_at if queue_item else None,
            assigned_to=queue_item.assigned_to if queue_item else None,
            error_message=fetch_url.error_message,
            created_at=fetch_url.created_at,
            updated_at=fetch_url.updated_at
        ))
    
    return items


@router.get("/stats", response_model=QueueStats)
async def get_queue_stats(db: AsyncSession = Depends(get_db)) -> QueueStats:
    """Get queue statistics."""
    
    # Get status counts
    status_counts = await db.execute(
        select(
            FetchURL.status,
            func.count(FetchURL.id)
        ).group_by(FetchURL.status)
    )
    
    status_dict = {
        FetchStatus.PENDING: 0,
        FetchStatus.IN_PROGRESS: 0,
        FetchStatus.COMPLETED: 0,
        FetchStatus.FAILED: 0
    }
    
    total = 0
    for status, count in status_counts:
        if status in status_dict:
            status_dict[status] = count
        total += count
    
    # Get fetch type counts
    type_counts = await db.execute(
        select(
            FetchURL.fetch_type,
            func.count(FetchURL.id)
        ).group_by(FetchURL.fetch_type)
    )
    
    type_dict = {}
    for fetch_type, count in type_counts:
        type_dict[fetch_type.value] = count
    
    # Get averages
    avg_result = await db.execute(
        select(
            func.avg(FetchURL.depth),
            func.avg(FetchURL.retry_count)
        )
    )
    avg_depth, avg_retry = avg_result.one()
    
    return QueueStats(
        total=total,
        pending=status_dict[FetchStatus.PENDING],
        in_progress=status_dict[FetchStatus.IN_PROGRESS],
        completed=status_dict[FetchStatus.COMPLETED],
        failed=status_dict[FetchStatus.FAILED],
        by_fetch_type=type_dict,
        average_depth=avg_depth or 0.0,
        average_retry_count=avg_retry or 0.0
    )


@router.get("/status", response_model=QueueStatusResponse)
async def get_queue_status_original(db: AsyncSession = Depends(get_db)) -> QueueStatusResponse:
    """Get queue running status."""
    processor = get_queue_processor()
    processor_status = processor.get_status()
    
    # Get status counts
    status_counts = await db.execute(
        select(
            FetchURL.status,
            func.count(FetchURL.id)
        ).group_by(FetchURL.status)
    )
    
    status_dict = {
        FetchStatus.PENDING: 0,
        FetchStatus.IN_PROGRESS: 0,
    }
    
    total = 0
    for status, count in status_counts:
        if status in status_dict:
            status_dict[status] = count
        total += count
    
    # Use the processor status
    return QueueStatusResponse(
        running=processor_status['running'],
        total_items=total,
        pending_items=status_dict[FetchStatus.PENDING],
        in_progress_items=status_dict[FetchStatus.IN_PROGRESS],
        throttle_ms=processor_status['throttle_ms']
    )


@router.post("/add", response_model=QueueItem)
async def add_to_queue(
    request: AddToQueueRequest,
    db: AsyncSession = Depends(get_db)
) -> QueueItem:
    """Add a URL to the fetch queue."""
    
    # Log the incoming request for debugging
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"Queue add request: url={request.url}, fetch_type={request.fetch_type}, priority={request.priority}")
    
    # Check if URL already exists
    existing = await db.execute(
        select(FetchURL).where(FetchURL.url == request.url)
    )
    fetch_url = existing.scalar_one_or_none()
    
    if not fetch_url:
        # Get parent URL if provided
        parent_id = None
        if request.parent_url:
            parent_result = await db.execute(
                select(FetchURL.id).where(FetchURL.url == request.parent_url)
            )
            parent_id = parent_result.scalar_one_or_none()
        
        # Create new FetchURL
        fetch_url = FetchURL(
            url=request.url,
            fetch_type=request.fetch_type,
            status=FetchStatus.PENDING,
            priority=request.priority,
            parent_url_id=parent_id,
            depth=1 if parent_id else 0,
            headers=request.headers,
            extra_metadata=request.metadata
        )
        db.add(fetch_url)
        await db.flush()
    else:
        # URL already exists - reset its status to PENDING so it can be re-processed
        fetch_url.status = FetchStatus.PENDING
        fetch_url.retry_count = 0
        fetch_url.error_message = None
        # Update fetch type if specified
        if request.fetch_type:
            fetch_url.fetch_type = request.fetch_type
        # Update priority if specified
        if request.priority is not None:
            fetch_url.priority = request.priority
    
    # Check if already in queue
    queue_result = await db.execute(
        select(FetchQueue).where(FetchQueue.url_id == fetch_url.id)
    )
    queue_item = queue_result.scalar_one_or_none()
    
    if not queue_item:
        # Add to queue
        queue_item = FetchQueue(
            url_id=fetch_url.id,
            priority=request.priority
        )
        db.add(queue_item)
    
    await db.commit()
    await db.refresh(fetch_url)
    
    return QueueItem(
        id=fetch_url.id,
        url=fetch_url.url,
        fetch_type=fetch_url.effective_fetch_type.value,
        status=fetch_url.status.value,
        priority=queue_item.priority,
        depth=fetch_url.depth,
        retry_count=fetch_url.retry_count,
        parent_url=request.parent_url,
        scheduled_at=queue_item.scheduled_at,
        assigned_to=queue_item.assigned_to,
        error_message=fetch_url.error_message,
        created_at=fetch_url.created_at,
        updated_at=fetch_url.updated_at
    )


@router.patch("/{url_id}", response_model=QueueItem)
async def update_queue_item(
    url_id: int,
    request: UpdateQueueItemRequest,
    db: AsyncSession = Depends(get_db)
) -> QueueItem:
    """Update a queue item's properties, including fetch type."""
    
    # Get the FetchURL
    result = await db.execute(
        select(FetchURL).where(FetchURL.id == url_id)
    )
    fetch_url = result.scalar_one_or_none()
    
    if not fetch_url:
        raise HTTPException(status_code=404, detail="URL not found")
    
    # Update fields
    if request.fetch_type is not None:
        fetch_url.fetch_type = request.fetch_type
    if request.status is not None:
        fetch_url.status = request.status
    if request.max_retries is not None:
        fetch_url.max_retries = request.max_retries
    
    # Update queue priority if exists
    if request.priority is not None:
        queue_result = await db.execute(
            select(FetchQueue).where(FetchQueue.url_id == url_id)
        )
        queue_item = queue_result.scalar_one_or_none()
        if queue_item:
            queue_item.priority = request.priority
        else:
            fetch_url.priority = request.priority
    
    await db.commit()
    await db.refresh(fetch_url)
    
    # Get parent URL if exists
    parent_url = None
    if fetch_url.parent_url_id:
        parent_result = await db.execute(
            select(FetchURL.url).where(FetchURL.id == fetch_url.parent_url_id)
        )
        parent_url = parent_result.scalar_one_or_none()
    
    return QueueItem(
        id=fetch_url.id,
        url=fetch_url.url,
        fetch_type=fetch_url.effective_fetch_type.value,
        status=fetch_url.status.value,
        priority=fetch_url.priority,
        depth=fetch_url.depth,
        retry_count=fetch_url.retry_count,
        parent_url=parent_url,
        scheduled_at=None,
        assigned_to=None,
        error_message=fetch_url.error_message,
        created_at=fetch_url.created_at,
        updated_at=fetch_url.updated_at
    )


@router.post("/batch-update")
async def batch_update_queue_items(
    request: BatchUpdateRequest,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Batch update multiple queue items including fetch type."""
    
    updates = {}
    if request.fetch_type is not None:
        updates['fetch_type'] = request.fetch_type
    if request.status is not None:
        updates['status'] = request.status
    if request.priority is not None:
        updates['priority'] = request.priority
    
    if not updates:
        return {"updated": 0, "message": "No updates provided"}
    
    # Update FetchURLs
    result = await db.execute(
        update(FetchURL)
        .where(FetchURL.id.in_(request.url_ids))
        .values(**updates)
    )
    
    await db.commit()
    
    return {
        "updated": result.rowcount,
        "message": f"Updated {result.rowcount} items"
    }


@router.delete("/{url_id}")
async def remove_from_queue(
    url_id: int,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """Remove a URL from the queue."""
    
    # Delete from queue
    await db.execute(
        delete(FetchQueue).where(FetchQueue.url_id == url_id)
    )
    
    # Update status to skipped
    await db.execute(
        update(FetchURL)
        .where(FetchURL.id == url_id)
        .values(status=FetchStatus.SKIPPED)
    )
    
    await db.commit()
    
    return {"message": "Removed from queue"}


@router.post("/clear")
async def clear_queue(
    status: Optional[FetchStatus] = None,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Clear the queue, optionally filtering by status."""
    
    # Get URLs to clear
    query = select(FetchURL.id)
    if status:
        query = query.where(FetchURL.status == status)
    
    result = await db.execute(query)
    url_ids = [row[0] for row in result]
    
    if url_ids:
        # Delete from queue
        await db.execute(
            delete(FetchQueue).where(FetchQueue.url_id.in_(url_ids))
        )
        
        # Update status to skipped
        await db.execute(
            update(FetchURL)
            .where(FetchURL.id.in_(url_ids))
            .values(status=FetchStatus.SKIPPED)
        )
        
        await db.commit()
    
    return {
        "cleared": len(url_ids),
        "message": f"Cleared {len(url_ids)} items from queue"
    }


@router.post("/start")
async def start_queue_processing(
    request: Optional[Dict[str, Any]] = None,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Start processing the queue with optional throttle."""
    processor = get_queue_processor()
    
    # Update throttle if provided
    throttle_ms = 1000  # Default
    if request and "throttle_ms" in request:
        throttle = request["throttle_ms"]
        if isinstance(throttle, int) and throttle >= 0:
            throttle_ms = throttle
    
    # Start the processor
    result = await processor.start(throttle_ms)
    return result


@router.post("/stop")
async def stop_queue_processing(
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Stop processing the queue."""
    processor = get_queue_processor()
    result = await processor.stop()
    return result


@router.post("/throttle")
async def update_queue_throttle(
    request: Dict[str, Any],
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Update the queue processing throttle."""
    processor = get_queue_processor()
    
    if "throttle_ms" not in request:
        raise HTTPException(status_code=400, detail="throttle_ms is required")
    
    throttle = request["throttle_ms"]
    if not isinstance(throttle, int) or throttle < 0:
        raise HTTPException(status_code=400, detail="throttle_ms must be a non-negative integer")
    
    result = processor.update_throttle(throttle)
    return result

