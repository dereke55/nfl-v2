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

router = APIRouter()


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


# In-memory queue storage (in production, use Redis or a database)
queue_items: Dict[str, QueueItem] = {}
queue_running = False
current_task = None


async def process_queue_item(item: QueueItem) -> None:
    """Process a single queue item."""
    try:
        item.status = QueueStatus.PROCESSING
        item.started_at = datetime.now()
        
        if item.type == QueueItemType.URL_FETCH and item.url:
            # Simulate URL fetching
            await asyncio.sleep(2)  # Simulate network delay
            
            # In production, actually fetch the URL here
            item.result = {
                "url": str(item.url),
                "status_code": 200,
                "content_length": 1024,
                "fetched_at": datetime.now().isoformat()
            }
            
        item.status = QueueStatus.COMPLETED
        item.completed_at = datetime.now()
        
    except Exception as e:
        item.status = QueueStatus.FAILED
        item.error = str(e)
        item.completed_at = datetime.now()


async def process_queue() -> None:
    """Process all pending items in the queue."""
    global queue_running
    
    while queue_running:
        # Find next pending item by priority
        pending_items = [
            item for item in queue_items.values() 
            if item.status == QueueStatus.PENDING
        ]
        
        if not pending_items:
            await asyncio.sleep(1)  # Wait before checking again
            continue
            
        # Sort by priority (higher first) and added_at
        pending_items.sort(key=lambda x: (-x.priority, x.added_at))
        next_item = pending_items[0]
        
        # Process the item
        await process_queue_item(next_item)
        
        # Small delay between items
        await asyncio.sleep(0.5)


@router.post("/add")
async def add_to_queue(
    request: AddToQueueRequest,
    background_tasks: BackgroundTasks,
) -> Dict[str, Any]:
    """Add URLs to the processing queue."""
    
    added_items = []
    
    for url in request.urls:
        item = QueueItem(
            url=url,
            type=request.type,
            priority=request.priority,
        )
        queue_items[item.id] = item
        added_items.append(item)
    
    # Start queue processing if not running
    global queue_running, current_task
    if not queue_running and added_items:
        queue_running = True
        background_tasks.add_task(process_queue)
    
    return {
        "added": len(added_items),
        "items": [item.dict() for item in added_items],
        "queue_size": len(queue_items),
        "queue_running": queue_running,
    }


@router.get("/items")
async def get_queue_items(
    status: Optional[QueueStatus] = None,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """Get items from the queue."""
    
    items = list(queue_items.values())
    
    # Filter by status if provided
    if status:
        items = [item for item in items if item.status == status]
    
    # Sort by status (pending first), priority, and added_at
    status_order = {
        QueueStatus.PROCESSING: 0,
        QueueStatus.PENDING: 1,
        QueueStatus.COMPLETED: 2,
        QueueStatus.FAILED: 3,
    }
    items.sort(key=lambda x: (status_order[x.status], -x.priority, x.added_at))
    
    # Limit results
    items = items[:limit]
    
    return [item.dict() for item in items]


@router.post("/start")
async def start_queue(background_tasks: BackgroundTasks) -> Dict[str, Any]:
    """Start processing the queue."""
    
    global queue_running, current_task
    
    if queue_running:
        return {
            "status": "already_running",
            "message": "Queue is already running",
        }
    
    queue_running = True
    background_tasks.add_task(process_queue)
    
    return {
        "status": "started",
        "message": "Queue processing started",
        "queue_size": len(queue_items),
    }


@router.post("/stop")
async def stop_queue() -> Dict[str, Any]:
    """Stop processing the queue."""
    
    global queue_running
    
    if not queue_running:
        return {
            "status": "already_stopped",
            "message": "Queue is not running",
        }
    
    queue_running = False
    
    return {
        "status": "stopped",
        "message": "Queue processing stopped",
        "pending_items": len([i for i in queue_items.values() if i.status == QueueStatus.PENDING]),
    }


@router.post("/clear")
async def clear_queue(
    only_completed: bool = False,
) -> Dict[str, Any]:
    """Clear items from the queue."""
    
    global queue_items
    
    if only_completed:
        # Remove only completed and failed items
        removed = 0
        for item_id in list(queue_items.keys()):
            if queue_items[item_id].status in [QueueStatus.COMPLETED, QueueStatus.FAILED]:
                del queue_items[item_id]
                removed += 1
        
        return {
            "removed": removed,
            "remaining": len(queue_items),
        }
    else:
        # Clear all items
        total = len(queue_items)
        queue_items = {}
        
        return {
            "removed": total,
            "remaining": 0,
        }


@router.delete("/item/{item_id}")
async def remove_from_queue(item_id: str) -> Dict[str, Any]:
    """Remove a specific item from the queue."""
    
    if item_id not in queue_items:
        raise HTTPException(status_code=404, detail="Queue item not found")
    
    item = queue_items[item_id]
    
    # Don't remove if currently processing
    if item.status == QueueStatus.PROCESSING:
        raise HTTPException(
            status_code=400, 
            detail="Cannot remove item that is currently being processed"
        )
    
    del queue_items[item_id]
    
    return {
        "removed": item.dict(),
        "queue_size": len(queue_items),
    }


@router.get("/status")
async def get_queue_status() -> Dict[str, Any]:
    """Get the current queue status."""
    
    # Count items by status
    status_counts = {
        QueueStatus.PENDING: 0,
        QueueStatus.PROCESSING: 0,
        QueueStatus.COMPLETED: 0,
        QueueStatus.FAILED: 0,
    }
    
    for item in queue_items.values():
        status_counts[item.status] += 1
    
    return {
        "running": queue_running,
        "total_items": len(queue_items),
        "status_counts": status_counts,
        "oldest_pending": min(
            (item.added_at for item in queue_items.values() if item.status == QueueStatus.PENDING),
            default=None
        ),
    }