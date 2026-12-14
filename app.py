import asyncio
import logging
import sys

from aiogram import Bot

from handlers import routers
from loader import bot, dp
from middlewares import ThrottlingMiddleware
from utils.notify_admins import on_startup_notify
from utils.set_bot_commands import set_default_commands


async def on_startup(bot: Bot) -> None:
    # Birlamchi komandalar (/start va /help)
    await set_default_commands(bot)

    # Bot ishga tushgani haqida adminga xabar berish
    await on_startup_notify(bot)


async def main() -> None:
    # Middleware'lar
    dp.message.middleware(ThrottlingMiddleware(rate_limit=0.5))

    # Handler'lar (tartib muhim: echo oxirida turadi)
    dp.include_routers(*routers)

    # Startup hook
    dp.startup.register(on_startup)

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())
