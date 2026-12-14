from aiogram import Router, types
from aiogram.filters import Command

router = Router()


@router.message(Command("help"))
async def bot_help(message: types.Message):
    text = (
        "Buyruqlar:\n",
        "/start - Botni ishga tushirish",
        "/help - Yordam",
        "/test - Testni boshlash"
    )

    await message.answer("\n".join(text))
