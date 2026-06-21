from __future__ import annotations

from collections import deque
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

import anyio

from mcp.server.mcpserver.exceptions import ToolError

if TYPE_CHECKING:
    pass


class TimeoutController(Protocol):
    async def run(self, operation: Callable[[], Awaitable[Any]]) -> Any: ...


class TimeoutMiddleware:
    def __init__(self, timeout_seconds: float) -> None:
        self.timeout_seconds = timeout_seconds

    async def run(self, operation: Callable[[], Awaitable[Any]]) -> Any:
        with anyio.move_on_after(self.timeout_seconds) as scope:
            result = await operation()

        if scope.cancel_called:
            raise ToolTimeoutError(self.timeout_seconds)

        return result


class RateLimitMiddleware:
    def __init__(self, max_calls: int, window_seconds: float) -> None:
        self.max_calls = max_calls
        self.window_seconds = window_seconds
        self._timestamps: deque[float] = deque()
        self._lock = anyio.Lock()

    async def acquire(self) -> None:
        now = anyio.current_time()

        async with self._lock:
            while self._timestamps and now - self._timestamps[0] >= self.window_seconds:
                self._timestamps.popleft()

            if len(self._timestamps) >= self.max_calls:
                retry_after_seconds = max(0.0, self.window_seconds - (now - self._timestamps[0]))
                raise ToolRateLimitError(
                    self.max_calls, self.window_seconds, retry_after_seconds
                )

            self._timestamps.append(now)


class ToolTimeoutError(ToolError):
    def __init__(self, timeout_seconds: float) -> None:
        super().__init__(f"Tool execution timed out after {timeout_seconds:g} seconds")


class ToolRateLimitError(ToolError):
    def __init__(self, max_calls: int, window_seconds: float, retry_after_seconds: float) -> None:
        super().__init__(
            f"Tool exceeded rate limit of {max_calls} calls per {window_seconds:g} seconds. "
            f"Retry after {retry_after_seconds:g} seconds."
        )


async def apply_timeout(
    timeout_controller: TimeoutController | None,
    operation: Callable[[], Awaitable[Any]],
) -> Any:
    if timeout_controller is not None:
        return await timeout_controller.run(operation)
    return await operation()


async def apply_rate_limit(
    rate_limiter: RateLimitMiddleware | None,
    operation: Callable[[], Awaitable[Any]],
) -> Any:
    if rate_limiter is not None:
        await rate_limiter.acquire()
    return await operation()