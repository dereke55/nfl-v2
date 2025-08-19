"""Queue processor service for handling fetch queue processing."""

import asyncio
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from urllib.parse import urlparse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from ..core.database import get_db_context
from ..models.fetcher import FetchURL, FetchStatus, FetchType, FetchQueue
from ..utils.advanced_fetch import advanced_fetch, basic_fetch
from ..fetcher.url_extractor import URLExtractor

logger = logging.getLogger(__name__)


class QueueProcessor:
    """Handles asynchronous processing of the fetch queue."""
    
    def __init__(self):
        self.running = False
        self.task: Optional[asyncio.Task] = None
        self.throttle_ms = 1000  # Default 1 second throttle
        self.processed_count = 0
        self.error_count = 0
        
    async def start(self, throttle_ms: int = 1000) -> Dict[str, Any]:
        """Start processing the queue."""
        if self.running:
            return {
                "status": "already_running",
                "message": "Queue processing is already running"
            }
        
        self.throttle_ms = throttle_ms
        self.running = True
        self.processed_count = 0
        self.error_count = 0
        
        # Start the processing task
        self.task = asyncio.create_task(self._process_queue())
        
        logger.info(f"Queue processing started with {throttle_ms}ms throttle")
        return {
            "status": "started",
            "message": f"Queue processing started with {throttle_ms}ms throttle"
        }
    
    async def stop(self) -> Dict[str, Any]:
        """Stop processing the queue."""
        if not self.running:
            return {
                "status": "not_running",
                "message": "Queue processing is not running"
            }
        
        self.running = False
        
        # Cancel the task if it exists
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        
        logger.info(f"Queue processing stopped. Processed: {self.processed_count}, Errors: {self.error_count}")
        return {
            "status": "stopped",
            "message": f"Queue processing stopped. Processed {self.processed_count} items with {self.error_count} errors",
            "processed": self.processed_count,
            "errors": self.error_count
        }
    
    def update_throttle(self, throttle_ms: int) -> Dict[str, Any]:
        """Update the throttle delay."""
        old_throttle = self.throttle_ms
        self.throttle_ms = throttle_ms
        
        logger.info(f"Queue throttle updated from {old_throttle}ms to {throttle_ms}ms")
        return {
            "status": "updated",
            "message": f"Throttle updated from {old_throttle}ms to {throttle_ms}ms",
            "throttle_ms": throttle_ms,
            "running": self.running
        }
    
    def get_status(self) -> Dict[str, Any]:
        """Get the current processor status."""
        return {
            "running": self.running,
            "throttle_ms": self.throttle_ms,
            "processed_count": self.processed_count,
            "error_count": self.error_count
        }
    
    async def _process_queue(self):
        """Main queue processing loop."""
        logger.info("Starting queue processing loop")
        
        while self.running:
            try:
                # Get next item from queue
                async with get_db_context() as db:
                    item = await self._get_next_queue_item(db)
                    
                    if not item:
                        # No items to process, wait a bit
                        await asyncio.sleep(1)
                        continue
                    
                    # Process the item
                    logger.info(f"Processing URL: {item.url}")
                    await self._process_item(db, item)
                    
                    # Apply throttle delay
                    if self.throttle_ms > 0:
                        await asyncio.sleep(self.throttle_ms / 1000.0)
                        
            except asyncio.CancelledError:
                logger.info("Queue processing cancelled")
                break
            except Exception as e:
                logger.error(f"Error in queue processing loop: {e}", exc_info=True)
                self.error_count += 1
                await asyncio.sleep(1)  # Brief pause on error
    
    async def _get_next_queue_item(self, db: AsyncSession) -> Optional[FetchURL]:
        """Get the next item from the queue to process."""
        # Find the highest priority pending item
        result = await db.execute(
            select(FetchURL)
            .join(FetchQueue, FetchQueue.url_id == FetchURL.id)
            .where(FetchURL.status == FetchStatus.PENDING)
            .order_by(FetchQueue.priority.desc(), FetchURL.created_at)
            .limit(1)
        )
        
        item = result.scalar_one_or_none()
        
        if item:
            # Mark as in progress
            item.status = FetchStatus.IN_PROGRESS
            item.updated_at = datetime.utcnow()
            await db.commit()
            await db.refresh(item)
        
        return item
    
    async def _process_item(self, db: AsyncSession, item: FetchURL):
        """Process a single queue item."""
        try:
            # Verify item is the correct type
            if not isinstance(item, FetchURL):
                logger.error(f"Item is not a FetchURL: type={type(item)}, value={item}")
                raise TypeError(f"Expected FetchURL, got {type(item)}")
            
            # Determine fetch method
            fetch_type = item.effective_fetch_type
            
            if fetch_type == FetchType.ADVANCED:
                # Use advanced fetching with Playwright
                logger.info(f"Using advanced fetch for {item.url}")
                content = await advanced_fetch(
                    item.url,
                    headers=item.headers,
                    use_cache=True,
                    force_refresh=False
                )
            else:
                # Use basic HTTP fetching
                logger.info(f"Using basic fetch for {item.url}")
                content = await basic_fetch(
                    item.url,
                    headers=item.headers,
                    use_cache=True,
                    force_refresh=False
                )
            
            # If content was fetched successfully
            if content:
                # Extract URLs if depth allows
                if item.depth < 3:  # Max depth of 3
                    # Create extractor without patterns (will use defaults)
                    extractor = URLExtractor()
                    # Use effective_fetch_type instead of fetch_type
                    parent_type = item.effective_fetch_type if hasattr(item, 'effective_fetch_type') else item.fetch_type
                    extracted_urls = extractor.extract_urls(
                        content, 
                        item.url, 
                        parent_fetch_type=parent_type,
                        max_urls=100  # Limit extraction per page
                    )
                    
                    # Add extracted URLs to the queue (only same domain)
                    domain = urlparse(item.url).netloc
                    logger.debug(f"Item type before loop: {type(item)}, item: {item}")
                    for url_info in extracted_urls:
                        try:
                            extracted_domain = urlparse(url_info['url']).netloc
                            if extracted_domain == domain:  # Same domain only
                                # Pass the FetchURL object, not a string
                                logger.debug(f"About to call _add_child_url with item type: {type(item)}")
                                await self._add_child_url(db, url_info['url'], item)
                        except Exception as e:
                            logger.error(f"Error adding child URL {url_info.get('url', 'unknown')}: {e}", exc_info=True)
                
                # Mark as completed
                item.status = FetchStatus.COMPLETED
                item.completed_at = datetime.utcnow()
                item.error_message = None
                self.processed_count += 1
                logger.info(f"Successfully processed {item.url}")
            else:
                # No content received
                raise Exception("No content received from fetch")
                
        except Exception as e:
            logger.error(f"Error processing {item.url}: {e}", exc_info=True)
            item.status = FetchStatus.FAILED
            item.error_message = str(e)
            item.retry_count += 1
            self.error_count += 1
            
            # If retries available, set back to pending
            if item.retry_count < item.max_retries:
                item.status = FetchStatus.RETRYING
                logger.info(f"Will retry {item.url} (attempt {item.retry_count}/{item.max_retries})")
        
        finally:
            item.updated_at = datetime.utcnow()
            await db.commit()
    
    async def _add_child_url(self, db: AsyncSession, url: str, parent: FetchURL):
        """Add a child URL to the queue if it doesn't exist."""
        # Debug logging
        logger.debug(f"_add_child_url called with url={url}, parent type={type(parent)}, parent={parent}")
        
        # Ensure parent is a FetchURL object
        if not isinstance(parent, FetchURL):
            logger.error(f"Parent is not a FetchURL object: {type(parent)}")
            return
            
        # Check if URL already exists
        existing = await db.execute(
            select(FetchURL).where(FetchURL.url == url)
        )
        
        if not existing.scalar_one_or_none():
            # Determine child priority (lower than parent)
            parent_priority = parent.priority if parent.priority is not None else 0
            child_priority = max(0, parent_priority - 1)
            
            # Create new FetchURL
            child = FetchURL(
                url=url,
                fetch_type=FetchType.AUTO,
                status=FetchStatus.PENDING,
                priority=child_priority,
                parent_url_id=parent.id,
                depth=parent.depth + 1,
                headers=parent.headers
            )
            db.add(child)
            await db.flush()  # Flush to get the ID
            
            # Add to queue
            queue_item = FetchQueue(
                url_id=child.id,
                priority=child_priority
            )
            db.add(queue_item)
            
            await db.flush()
            logger.debug(f"Added child URL to queue: {url}")


# Global instance
_queue_processor: Optional[QueueProcessor] = None


def get_queue_processor() -> QueueProcessor:
    """Get the global queue processor instance."""
    global _queue_processor
    if _queue_processor is None:
        _queue_processor = QueueProcessor()
    return _queue_processor