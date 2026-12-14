from aiogram import Router, types, F
from aiogram.filters import CommandStart
from aiogram.types import  ReplyKeyboardMarkup, KeyboardButton, CallbackQuery, Message

router = Router()

keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="Profil"),
            KeyboardButton(text="Sozlamalar"),
        ],
        [
            KeyboardButton(text="Yordam"),
            KeyboardButton(text="Testni işlaşni boşlaş"),
        ]
    ],
    resize_keyboard=True 
)
@router.message(CommandStart())
async def bot_start(message:Message):
    await message.answer(
        "Assalomu alaykum! Men STEM-botman. Sizga STEM sohalarida bilim berish va testlar orqali o'z bilimlaringizni sinash imkonini beraman. Quyidagi tugmalardan foydalanib, botning turli funksiyalarini o'rganishingiz mumkin.",
        reply_markup=keyboard
    )
@router.message(F.text == "Profile")
async def profile(message: Message):
    await message.answer("👤 Sizning profilingiz.")

@router.message(F.text == "Sozlamalar")
async def settings(message: Message):
    await message.answer("⚙️ Sozlamalar bölimi")

