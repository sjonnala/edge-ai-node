"""In-process asyncio pub/sub bus.

Phases publish events; subscribers receive them via async iterators. This is
deliberately tiny — no broker, no persistence — because everything runs in a
single Python process on the Pi 5. If we ever need cross-process delivery
(e.g. a separate vision daemon) we can swap this implementation for ZeroMQ or
Redis Streams without changing the public API.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import AsyncIterator
from typing import TypeVar

from pydantic import BaseModel

E = TypeVar("E", bound=BaseModel)


class EventBus:
    def __init__(self) -> None:
        # type -> list of queues, one per subscriber
        self._subscribers: dict[type[BaseModel], list[asyncio.Queue]] = defaultdict(list)

    async def publish(self, event: BaseModel) -> None:
        """Fan-out to all subscribers of this concrete event type."""
        for q in self._subscribers[type(event)]:
            await q.put(event)

    def subscribe(self, event_type: type[E], maxsize: int = 100) -> AsyncIterator[E]:
        """Get an async iterator that yields events of the given type."""
        q: asyncio.Queue = asyncio.Queue(maxsize=maxsize)
        self._subscribers[event_type].append(q)

        async def _iter() -> AsyncIterator[E]:
            try:
                while True:
                    yield await q.get()
            finally:
                self._subscribers[event_type].remove(q)

        return _iter()


# Module-level singleton — phases share it via `from core.bus import bus`.
bus = EventBus()
