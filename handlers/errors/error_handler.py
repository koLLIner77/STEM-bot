import logging

from aiogram import Router
from aiogram.exceptions import (
    TelegramAPIError,
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramNotFound,
    TelegramRetryAfter,
    TelegramUnauthorizedError,
)
from aiogram.types import ErrorEvent

router = Router()


@router.error()
async def errors_handler(event: ErrorEvent):
    """
    Global exception handler.
    Returning any value (not UNHANDLED) marks the error as handled.
    """
    exception = event.exception
    update = event.update

    if isinstance(exception, TelegramForbiddenError):
        logging.error("Forbidden: %s", exception)
    elif isinstance(exception, TelegramNotFound):
        logging.error("Not Found: %s", exception)
    elif isinstance(exception, TelegramUnauthorizedError):
        logging.error("Unauthorized (check BOT_TOKEN): %s", exception)
    elif isinstance(exception, TelegramRetryAfter):
        logging.error("RetryAfter: %s\nUpdate: %s", exception, update)
    elif isinstance(exception, TelegramBadRequest):
        logging.error("BadRequest: %s\nUpdate: %s", exception, update)
    elif isinstance(exception, TelegramAPIError):
        logging.error("TelegramAPIError: %s\nUpdate: %s", exception, update)
    else:
        logging.error("Update: %s\n%s", update, exception, exc_info=exception)

    return True
