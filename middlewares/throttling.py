import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.dispatcher.flags import get_flag
from aiogram.types import TelegramObject


class ThrottlingMiddleware(BaseMiddleware):
    """Drops updates from a user that arrive faster than `rate_limit` seconds."""

    def __init__(self, rate_limit: float = 1.0):
        self.rate_limit = rate_limit
        self._last_call: dict[tuple[int, str], float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None:
            return await handler(event, data)

        limit = get_flag(data, "throttling_rate_limit", default=self.rate_limit)
        key = get_flag(data, "throttling_key", default="default")

        now = time.monotonic()
        bucket = (user.id, key)
        last = self._last_call.get(bucket)

        if last is not None and now - last < limit:
            return None  # too fast -> ignore this update

        self._last_call[bucket] = now

        # keep memory small
        if len(self._last_call) > 10_000:
            self._last_call = {
                k: t for k, t in self._last_call.items() if now - t < 60
            }

        return await handler(event, data)
