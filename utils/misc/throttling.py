from aiogram.dispatcher.flags import FlagGenerator

flags = FlagGenerator()


def rate_limit(limit: float, key: str | None = None):
    """
    Decorator for configuring rate limit and key on a specific handler.
    Works together with middlewares.ThrottlingMiddleware (aiogram 3 flags).

    Usage:
        @router.message(Command("help"))
        @rate_limit(5, key="help")
        async def bot_help(message): ...
    """

    def decorator(func):
        func = flags.throttling_rate_limit(limit)(func)
        if key:
            func = flags.throttling_key(key)(func)
        return func

    return decorator
