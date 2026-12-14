from aiogram import Bot, types


async def set_default_commands(bot: Bot) -> None:
    await bot.set_my_commands(
        [
            types.BotCommand(command="start", description="Botni işga tuşuriş"),
            types.BotCommand(command="help", description="Yordam"),
            types.BotCommand(command="test", description="Test işlaşni boşlaş"),
        ]
    )
