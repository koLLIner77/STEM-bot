# STEM-bot

A Telegram bot for testing students' knowledge in STEM subjects. It sends randomly selected multiple-choice questions as Telegram quiz polls, gives instant feedback, and shows the final score at the end. Questions that need a diagram or figure are sent together with an image.

Built with [aiogram 3](https://docs.aiogram.dev/). The bot interface is in Uzbek; the question bank is stored in JSON, so it can be written in any language.

## Features

- Picks **10 random questions** from the question bank for every test
- Sends questions one by one as **quiz polls** with a built-in countdown
- **2-minute time limit** per question. When time runs out, the bot shows the correct answer and moves on automatically
- Instant feedback after every answer, with an explanation
- Supports **image-based questions** (graphs, diagrams, tables)
- Final result with score and percentage
- `/stop` to end a test early
- Long questions (over Telegram's 300-character poll limit) are sent as a normal message, with a short poll below it

## Commands

| Command / button | Description |
| --- | --- |
| `/test` or the **Testni ishlashni boshlash** button | Start a new test |
| `/stop` | Stop the current test and see the score so far |

## Project structure

```
STEM-bot/
├── app.py                      # entry point
├── loader.py                   # bot and dispatcher setup
├── requirements.txt
├── .env                        # secrets (not committed)
├── .gitignore
├── data/
│   └── config.py               # reads settings from .env
├── handlers/
│   ├── errors/
│   │   └── error_handler.py
│   └── users/
│       ├── start.py
│       ├── help.py
│       └── test.py             # test logic
├── middlewares/
│   └── throttling.py
├── utils/
│   ├── db_api/
│   ├── misc/
│   │   ├── logging.py
│   │   └── throttling.py
│   ├── notify_admins.py
│   └── set_bot_commands.py
└── questions/
    ├── math.json               # question bank
    ├── question_5.png          # images used by questions
    ├── question_6.png
    └── ...
```

The project is built on an aiogram 3 bot template. Some parts (such as `utils/db_api/`) are not used yet and are kept as a base for scaling the project later.

`test.py` finds the `questions/` folder automatically by searching upward from its own location, so it keeps working if the file is moved.

## Installation

Requires Python 3.9 or newer.

```bash
git clone https://github.com/<your-username>/STEM-bot.git
cd STEM-bot

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

Create a bot with [@BotFather](https://t.me/BotFather) to get a token, then create a `.env` file in the project root:

```env
BOT_TOKEN=your-bot-token
```

Use the variable names that `data/config.py` expects (for example, the template may also read `ADMINS`). **Never commit `.env` to GitHub.**

Start the bot:

```bash
python app.py
```

## Question format

Questions are stored in `questions/math.json` as a list of objects:

```json
{
  "id": 5,
  "question": "Archie kicked a football multiple times, and the distances are shown in the diagram. ...",
  "options": ["6", "7", "9", "10"],
  "correct_answer": 0,
  "feedback": "Read the kick distances from the diagram, order them, ...",
  "image": "question_5.png"
}
```

| Field | Required | Description |
| --- | --- | --- |
| `id` | yes | Unique question number |
| `question` | yes | The question text |
| `options` | yes | List of answer options (2 to 10) |
| `correct_answer` | yes | **Index** of the correct option, starting from `0` |
| `feedback` | yes | Explanation shown after the answer |
| `image` | no | Image file name inside the `questions/` folder |

Extra fields (such as `source_answer` or `review_note`) are ignored by the bot, so you can use them for your own notes.

### Telegram limits

The bot shortens text automatically when needed, but keeping to these limits gives the best result:

- Poll question: 300 characters (longer questions are sent as a separate message)
- Each answer option: 100 characters
- Poll explanation: 200 characters (the full feedback is still sent as a message)

## Configuration

Settings are at the top of `handlers/users/test.py`:

```python
TIME_LIMIT = 180          # seconds per question (Telegram allows 5-600)
QUESTIONS_PER_TEST = 10   # questions in one test
```

## How it works

1. A user sends `/test`. The bot picks random questions and stores the user's test state in memory.
2. Each question is sent as a quiz poll (with its image first, if it has one) and a timer starts.
3. When the user answers, the timer is cancelled, the bot replies with the result and explanation, and sends the next question.
4. If time runs out first, the bot closes the poll, shows the correct answer, and moves on.
5. After the last question, the bot sends the final score.

Test progress is kept in memory, so it is lost if the bot restarts.

## Adding new questions

1. Add a new object to `questions/math.json`.
2. If the question needs a figure, save the image in `questions/` and set `"image"` to its file name.
3. Restart the bot.

To add another subject, create a new JSON file in `questions/` using the same format.

## Roadmap

- [ ] More subjects (physics, chemistry, biology, informatics)
- [ ] Subject selection menu
- [ ] Saving results to a database
- [ ] Per-user statistics and mistake review

## License

Add a license of your choice (for example, MIT) before publishing.