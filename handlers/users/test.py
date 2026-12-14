
import asyncio
import json
import logging
import os
import random
from pathlib import Path

from aiogram import Router, Bot, F
from aiogram.enums import PollType
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import Message, PollAnswer, FSInputFile

router = Router()
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]  # handlers/user/test.py -> STEM-bot
QUESTIONS_DIR = str(BASE_DIR / "questions")

with open(os.path.join(QUESTIONS_DIR, "math.json"), "r", encoding="utf-8") as file:
    questions = json.load(file)

# Har bir foydalanuvchining test holati
active_tests = {}

# Har bir savol uchun vaqt (sekund). Telegram open_period: 5-600 oralig'ida bo'lishi kerak.
TIME_LIMIT = 180

# Bitta testdagi savollar soni
QUESTIONS_PER_TEST = 10

# Telegram cheklovlari
MAX_POLL_QUESTION = 300
MAX_POLL_OPTION = 100
MAX_EXPLANATION = 200


def shorten(text, limit: int) -> str:
    """Matnni Telegram limitiga moslab qisqartiradi."""
    text = str(text)
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


async def safe_stop_poll(bot: Bot, chat_id: int, message_id: int):
    """Poll allaqachon yopilgan bo'lsa ham xatolik chiqarmaydi."""
    try:
        await bot.stop_poll(chat_id=chat_id, message_id=message_id)
    except TelegramBadRequest:
        pass


def cancel_timer(test: dict):
    timer = test.get("timer_task")
    if timer and not timer.done():
        timer.cancel()


async def send_next_question(bot: Bot, user_id: int):
    """Foydalanuvchiga navbatdagi savolni yuboradi."""

    test = active_tests.get(user_id)
    if not test:
        return

    chat_id = test["chat_id"]
    number = test["index"] + 1
    total = len(test["questions"])
    question = test["questions"][test["index"]]

    # JSON ichidagi ma'lumotlar
    options = question["options"]
    correct_answer = question["correct_answer"]

    if not 0 <= correct_answer < len(options):
        raise ValueError(
            f"Noto'g'ri correct_answer indeksi: {question['id']}"
        )

    # Agar savol uchun rasm mavjud bo'lsa (questions/ papkasidan olinadi)
    image_name = question.get("image")

    if image_name:
        full_path = os.path.join(QUESTIONS_DIR, image_name)

        if os.path.isfile(full_path):
            await bot.send_photo(
                chat_id=chat_id,
                photo=FSInputFile(full_path)
            )
        else:
            logger.warning(
                "Savol #%s uchun rasm topilmadi: %s", question["id"], full_path
            )

    # Poll savoli 300 belgidan oshmasligi kerak.
    # Uzun savollar alohida xabar sifatida yuboriladi.
    prefix = f"{number}/{total}. "
    poll_question = prefix + question["question"]

    if len(poll_question) > MAX_POLL_QUESTION:
        await bot.send_message(
            chat_id=chat_id,
            text=f"❓ Savol {number}/{total}\n\n{question['question']}"
        )
        poll_question = prefix + "To'g'ri javobni tanlang:"

    sent_message = await bot.send_poll(
        chat_id=chat_id,
        question=poll_question,
        options=[shorten(option, MAX_POLL_OPTION) for option in options],
        type=PollType.QUIZ,
        correct_option_id=correct_answer,
        is_anonymous=False,
        explanation=shorten(question["feedback"], MAX_EXPLANATION),
        # Telegramning o'zida ham teskari sanoq ko'rinadi
        open_period=TIME_LIMIT
    )

    # Poll identifikatorlarini saqlaymiz
    test["poll_id"] = sent_message.poll.id
    test["message_id"] = sent_message.message_id
    test["processing"] = False

    # Vaqt hisoblagichni ishga tushiramiz
    test["timer_task"] = asyncio.create_task(
        question_timeout(bot, user_id, sent_message.poll.id)
    )


async def next_or_finish(bot: Bot, user_id: int):

    test = active_tests.get(user_id)

    if not test:
        return

    test["index"] += 1

    if test["index"] < len(test["questions"]):

        await send_next_question(bot, user_id)

    else:
        score = test["score"]
        total = len(test["questions"])

        await bot.send_message(
            chat_id=test["chat_id"],
            text=(
                "🏁 Test yakunlandi!\n\n"
                f"Natija: {score}/{total}\n"
                f"Foiz: {score / total * 100:.0f}%"
            )
        )

        active_tests.pop(user_id, None)


async def question_timeout(
    bot: Bot,
    user_id: int,
    poll_id: str
):
    """Vaqt tugasa, to'g'ri javobni ko'rsatadi."""

    await asyncio.sleep(TIME_LIMIT)

    test = active_tests.get(user_id)

    if not test:
        return

    if test["poll_id"] != poll_id or test["processing"]:
        return

    test["processing"] = True

    question = test["questions"][test["index"]]
    correct_index = question["correct_answer"]
    correct_option = question["options"][correct_index]

    await safe_stop_poll(bot, test["chat_id"], test["message_id"])

    await bot.send_message(
        chat_id=test["chat_id"],
        text=(
            "⏰ Vaqt tugadi!\n\n"
            f"To'g'ri javob: {correct_option}\n\n"
            f"{question['feedback']}"
        )
    )

    await next_or_finish(bot, user_id)


@router.message(Command("test"))
@router.message(F.text == "Testni ishlashni boshlash")
async def start_test(message: Message, bot: Bot):

    user_id = message.from_user.id

    if user_id in active_tests:
        await message.answer(
            "Siz allaqachon test ishlayapsiz!\n"
            "Testni to'xtatish uchun /stop buyrug'ini yuboring."
        )
        return

    if not questions:
        await message.answer("Savollar bazasi bo'sh!")
        return

    # Tasodifiy savollar tanlash
    selected_questions = random.sample(
        questions,
        k=min(QUESTIONS_PER_TEST, len(questions))
    )

    active_tests[user_id] = {
        "questions": selected_questions,
        "index": 0,
        "score": 0,
        "chat_id": message.chat.id,
        "poll_id": None,
        "message_id": None,
        "processing": False,
        "timer_task": None
    }

    await message.answer(
        f"Test boshlandi!\n"
        f"Savollar soni: {len(selected_questions)}\n"
        f"Har bir savol uchun vaqt: {TIME_LIMIT} sekund."
    )

    try:
        await send_next_question(bot, user_id)
    except Exception:
        # Xatolik bo'lsa foydalanuvchi "allaqachon test ishlayapsiz" holatida qotib qolmasin
        logger.exception("Birinchi savolni yuborishda xatolik")
        test = active_tests.pop(user_id, None)
        if test:
            cancel_timer(test)
        await message.answer(
            "Testni boshlashda xatolik yuz berdi. Keyinroq qayta urinib ko'ring."
        )


@router.message(Command("stop"))
async def stop_test(message: Message, bot: Bot):
    """Foydalanuvchi testni o'zi to'xtatishi uchun."""

    user_id = message.from_user.id
    test = active_tests.pop(user_id, None)

    if not test:
        await message.answer("Hozir faol test yo'q.")
        return

    cancel_timer(test)

    if test["message_id"]:
        await safe_stop_poll(bot, test["chat_id"], test["message_id"])

    await message.answer(
        "⛔ Test to'xtatildi.\n\n"
        f"Javob berilgan savollar: {test['index']}\n"
        f"To'g'ri javoblar: {test['score']}"
    )


@router.poll_answer()
async def check_answer(poll_answer: PollAnswer, bot: Bot):

    user_id = poll_answer.user.id

    test = active_tests.get(user_id)

    if not test:
        return

    if poll_answer.poll_id != test["poll_id"]:
        return

    if test["processing"]:
        return

    if not poll_answer.option_ids:
        return

    test["processing"] = True

    # Timer'ni to'xtatish
    cancel_timer(test)

    question = test["questions"][test["index"]]

    selected_answer = poll_answer.option_ids[0]
    correct_answer = question["correct_answer"]

    await safe_stop_poll(bot, test["chat_id"], test["message_id"])

    if selected_answer == correct_answer:

        test["score"] += 1

        result = "✅ To'g'ri javob!"

    else:

        correct_option = question["options"][correct_answer]

        result = (
            "❌ Noto'g'ri javob!\n"
            f"To'g'ri javob: {correct_option}"
        )

    await bot.send_message(
        chat_id=test["chat_id"],
        text=f"{result}\n\n{question['feedback']}"
    )

    await next_or_finish(bot, user_id)

"""
import json
import random
import asyncio
import os

from aiogram import Router, Bot, F
from aiogram.filters import Command
from aiogram.types import Message, PollAnswer, FSInputFile
from aiogram.enums import PollType

router = Router()

with open("questions/math.json", "r", encoding="utf-8") as file:
    questions = json.load(file)

# Har bir foydalanuvchining test holati
active_tests = {}

# Har bir savol uchun vaqt (sekund)
TIME_LIMIT = 60

# Loyiha asosiy papkasi
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

async def send_next_question(bot: Bot, user_id: int):
    #Foydalanuvchiga navbatdagi savolni yuboradi.

    test = active_tests[user_id]
    question = test["questions"][test["index"]]
    # Agar savol uchun rasm mavjud bo'lsa
    image_path = question.get("image")

    if image_path:
        full_path = os.path.join(BASE_DIR, image_path)

        await bot.send_photo(
            chat_id=test["chat_id"],
            photo=FSInputFile(full_path)
        )

    # JSON ichidagi ma'lumotlar
    options = question["options"]
    correct_answer = question["correct_answer"]

    if not 0 <= correct_answer < len(options):
        raise ValueError(
            f"Noto'g'ri correct_answer indeksi: {question['id']}"
        )

    sent_message = await bot.send_poll(
        chat_id=test["chat_id"],
        question=question["question"],
        options=options,
        type=PollType.QUIZ,
        correct_option_id=correct_answer,
        is_anonymous=False,
        explanation=question["feedback"]
    )

    # Poll identifikatorlarini saqlaymiz
    test["poll_id"] = sent_message.poll.id
    test["message_id"] = sent_message.message_id
    test["processing"] = False


async def next_or_finish(bot: Bot, user_id: int):

    test = active_tests[user_id]

    test["index"] += 1

    if test["index"] < len(test["questions"]):

        await send_next_question(bot, user_id)

    else:
        score = test["score"]
        total = len(test["questions"])

        await bot.send_message(
            chat_id=test["chat_id"],
            text=(
                "🏁 Test yakunlandi!\n\n"
                f"Natija: {score}/{total}\n"
                f"Foiz: {score / total * 100:.0f}%"
            )
        )

        del active_tests[user_id]


async def question_timeout(
    bot: Bot,
    user_id: int,
    poll_id: str
):

    await asyncio.sleep(TIME_LIMIT)

    test = active_tests.get(user_id)

    if not test:
        return

    if test["poll_id"] != poll_id or test["processing"]:
        return

    test["processing"] = True

    question = test["questions"][test["index"]]
    correct_index = question["correct_answer"]
    correct_option = question["options"][correct_index]

    await bot.stop_poll(
        chat_id=test["chat_id"],
        message_id=test["message_id"]
    )

    await bot.send_message(
        chat_id=test["chat_id"],
        text=(
            "⏰ Vaqt tugadi!\n\n"
            f"To'g'ri javob: {correct_option}\n\n"
            f"{question['feedback']}"
        )
    )

    await next_or_finish(bot, user_id)



@router.message(Command("test"))
@router.message(F.text == "Testni ishlashni boshlash")
async def start_test(message: Message, bot: Bot):

    user_id = message.from_user.id

    if user_id in active_tests:
        await message.answer("Siz allaqachon test ishlayapsiz!")
        return

    if not questions:
        await message.answer("Savollar bazasi bo'sh!")
        return

    # 10 ta tasodifiy savol tanlash
    selected_questions = random.sample(
        questions,
        k=min(10, len(questions))
    )

    active_tests[user_id] = {
        "questions": selected_questions,
        "index": 0,
        "score": 0,
        "chat_id": message.chat.id,
        "poll_id": None,
        "message_id": None,
        "processing": False,
        "timer_task": None
    }

    await message.answer(
        f"Test boshlandi!\n"
        f"Savollar soni: {len(selected_questions)}\n"
        f"Har bir savol uchun vaqt: {TIME_LIMIT} sekund."
    )

    await send_next_question(bot, user_id)


@router.poll_answer()
async def check_answer(poll_answer: PollAnswer, bot: Bot):

    user_id = poll_answer.user.id

    test = active_tests.get(user_id)

    if not test:
        return

    if poll_answer.poll_id != test["poll_id"]:
        return

    if test["processing"]:
        return

    if not poll_answer.option_ids:
        return

    test["processing"] = True

    # Timer'ni to'xtatish
    timer = test["timer_task"]

    if timer and not timer.done():
        timer.cancel()

    question = test["questions"][test["index"]]

    selected_answer = poll_answer.option_ids[0]
    correct_answer = question["correct_answer"]

    await bot.stop_poll(
        chat_id=test["chat_id"],
        message_id=test["message_id"]
    )

    if selected_answer == correct_answer:

        test["score"] += 1

        result = "✅ To'g'ri javob!"

    else:

        correct_option = question["options"][correct_answer]

        result = (
            "❌ Noto'g'ri javob!\n"
            f"To'g'ri javob: {correct_option}"
        )

    await bot.send_message(
        chat_id=test["chat_id"],
        text=f"{result}\n\n{question['feedback']}"
    )

    await next_or_finish(bot, user_id)
"""