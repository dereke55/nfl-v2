# Queue Throttle Feature

## Overview
The queue throttle feature allows you to control the delay between processing queue items. This is useful for:
- Preventing rate limiting from external APIs
- Reducing server load during processing
- Giving you more control over crawling speed

## Features Implemented

### Backend
1. **Queue Processor Service** (`backend/src/nfl_analyzer/services/queue_processor.py`)
   - Asynchronous queue processing with configurable throttle
   - Start/stop queue processing
   - Dynamic throttle updates while running
   - Automatic URL extraction and child URL queueing
   - Retry mechanism for failed items

2. **API Endpoints** (`backend/src/nfl_analyzer/api/endpoints/queue.py`)
   - `POST /api/v1/queue/start` - Start queue with optional throttle_ms parameter
   - `POST /api/v1/queue/stop` - Stop queue processing
   - `POST /api/v1/queue/throttle` - Update throttle while queue is running
   - `GET /api/v1/queue/status` - Get current status including throttle value

### Frontend
1. **UI Controls** (`frontend/src/pages/Fetcher.tsx`)
   - Visual throttle display in the Fetch Queue component
   - Click-to-edit throttle value
   - Real-time updates when throttle changes
   - Shows current throttle in milliseconds

## Usage

### Setting Initial Throttle
When starting the queue, you can specify the initial throttle:
```javascript
// Frontend
startQueueMutation.mutate({ throttle_ms: 2000 }); // 2 second delay
```

### Updating Throttle While Running
The throttle can be updated even while the queue is processing:
1. Click on the current throttle value in the UI
2. Enter a new value (in milliseconds)
3. Press Enter or click Save

### API Examples
```bash
# Start queue with 2 second throttle
curl -X POST http://localhost:8001/api/v1/queue/start \
  -H "Content-Type: application/json" \
  -d '{"throttle_ms": 2000}'

# Update throttle to 500ms
curl -X POST http://localhost:8001/api/v1/queue/throttle \
  -H "Content-Type: application/json" \
  -d '{"throttle_ms": 500}'

# Check current status
curl http://localhost:8001/api/v1/queue/status
```

## Configuration

### Default Values
- Default throttle: 1000ms (1 second)
- Minimum throttle: 0ms (no delay)
- Maximum recommended: 10000ms (10 seconds)

### Performance Considerations
- Lower throttle values (< 500ms) = Faster processing, higher server load
- Higher throttle values (> 2000ms) = Slower processing, lower server load
- Recommended for external APIs: 1000-2000ms to avoid rate limiting

## Implementation Details

### How It Works
1. The queue processor runs in an asyncio task
2. After processing each item, it sleeps for `throttle_ms / 1000.0` seconds
3. The throttle can be updated at any time via the API
4. The new throttle takes effect on the next item processed

### Queue Processing Flow
1. Get next pending item from queue (highest priority first)
2. Mark item as IN_PROGRESS
3. Fetch the URL using appropriate method (basic/advanced)
4. Extract child URLs if depth < 3
5. Mark item as COMPLETED or FAILED
6. Apply throttle delay
7. Repeat

## Testing

A test script is available at `/tmp/test_throttle.py` that verifies:
- Starting queue with specific throttle
- Updating throttle while running
- Stopping queue
- Status reporting

Run it with:
```bash
uv run python /tmp/test_throttle.py
```

## Future Enhancements
- Per-domain throttling
- Adaptive throttling based on response times
- Throttle presets for common scenarios
- Visual indicator of processing speed in UI