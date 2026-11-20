"""Server-Sent Events (SSE) Event Broadcaster.
Maintains subscriber queues and dispatches real-time feedback submissions
to connected dashboard clients.
"""

from __future__ import annotations

import json
import logging
import queue
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


class SSEManager:
    """Thread-safe Server-Sent Events broker."""

    def __init__(self) -> None:
        self.subscribers: List[queue.Queue] = []

    def subscribe(self) -> queue.Queue:
        """Register a new client queue."""
        q: queue.Queue = queue.Queue(maxsize=50)
        self.subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue) -> None:
        """Remove a client queue when disconnected."""
        if q in self.subscribers:
            self.subscribers.remove(q)

    def broadcast(self, data: Dict[str, Any], event_type: str = "feedback") -> None:
        """Publish a message to all active listeners."""
        payload = {"event": event_type, "data": data}
        dead_queues = []
        for q in self.subscribers:
            try:
                q.put_nowait(payload)
            except queue.Full:
                dead_queues.append(q)
            except Exception as e:
                logger.warning(f"Error publishing SSE message: {e}")
                dead_queues.append(q)

        for q in dead_queues:
            self.unsubscribe(q)


# Global singleton instance
sse_broadcaster = SSEManager()
