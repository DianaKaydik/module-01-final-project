from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import credentials

from gpt import ChatGptService
from util import (
    load_message,
    load_prompt,
    send_image,
    send_text,
    send_text_buttons,
    show_main_menu,
)

chat_states = {}
gpt_services = {}
recommend_services = {}


# Command /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_states[update.effective_user.id] = "DEFAULT"

    text = load_message('main')
    await send_image(update, context, 'main')
    await send_text(update, context, text)

    await show_main_menu(
        update,
        context,
        {
            "start": "Головне меню",
            "random": "Дізнатися випадковий цікавий факт 🧠",
            "gpt": "Задати питання чату GPT 🤖",
            "talk": "Поговорити з відомою особистістю 👤",
            "quiz": "Взяти участь у квізі ❓",
            "translate": "Перекласти текст 🌐",
            "recommend": "Отримати рекомендації 💡",
        },
    )


# Command /random
async def random(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_states[update.effective_user.id] = "RANDOM"

    await send_image(update, context, "random")

    text = load_message("random")
    await send_text(update, context, text)

    prompt = load_prompt("random")
    answer = await chat_gpt.send_question(prompt, "Дай факт")

    await send_text_buttons(
        update,
        context,
        answer,
        {
            "random_end": "Закінчити",
            "random_more": "Хочу ще факт",
        },
    )


async def random_buttons_query_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    if not update.callback_query :
        return

    await update.callback_query.answer()

    user_id = update.effective_user.id
    state = chat_states.get(user_id)

    if state != "RANDOM":
        return

    query = update.callback_query.data

    if query == "random_end":
        await start(update, context)
    elif query == "random_more":
        await random(update, context)


# Command /gpt
async def gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_states[user_id] = "GPT"

    await send_image(update, context, "gpt")
    await send_text(update, context, load_message("gpt"))

    gpt_services[update.effective_user.id] = ChatGptService(credentials.GPT_API_KEY)


async def plain_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = chat_states.get(user_id)

    if state == "GPT":
        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action=ChatAction.TYPING
        )

        response = await gpt_services[user_id].add_message(
            update.message.text
        )
        await send_text(update, context, response)

    elif state == "TALK":
        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action=ChatAction.TYPING
        )

        response = await gpt_services[user_id].add_message(
            update.message.text
        )

        await send_text_buttons(
            update,
            context,
            response,
            {
                "talk_end": "Закінчити",
            },
        )

    elif state == "QUIZ":
        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action=ChatAction.TYPING
        )

        response = await gpt_services[user_id].add_message(
            update.message.text
        )

        await send_text_buttons(
            update,
            context,
            response,
            {
                "quiz_more": "Ще питання \U0001F504",
                "quiz_change": "Змінити тему \U0001F500",
                "quiz_end": "Завершити \U0001F6AA",
            },
        )

    elif state == "TRANSLATE_ORIGINAL":
        context.user_data["language_from"] = update.message.text

        chat_states[user_id] = "TRANSLATE_TARGET"
        await send_text(
            update,
            context,
            "На яку мову перекласти текст?",
        )

    elif state == "TRANSLATE_TARGET":
        context.user_data["language_to"] = update.message.text

        chat_states[user_id] = "TRANSLATE_TEXT"
        await send_text(
            update,
            context,
            "Надішли текст, який потрібно перекласти."
        )

    elif state == "TRANSLATE_TEXT":
        context.user_data["text_to_translate"] = update.message.text

        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action=ChatAction.TYPING
        )

        translator = ChatGptService(credentials.GPT_API_KEY)
        translator.set_prompt(load_prompt("translate"))

        prompt = (
            f"Original language: {context.user_data['language_from']}\n"
            f"Target language: {context.user_data['language_to']}\n"
            f"Text: {context.user_data['text_to_translate']}"
        )

        response = await translator.add_message(prompt)
        await send_text(update, context, response)

        chat_states[user_id] = "DEFAULT"

    elif state == "RECOMMEND":
        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action=ChatAction.TYPING
        )

        recommend_services[user_id] = ChatGptService(
            credentials.GPT_API_KEY
        )
        recommend_services[user_id].set_prompt(
            load_prompt("recommend")
        )

        response = await recommend_services[user_id].add_message(
            update.message.text
        )

        await send_text_buttons(
            update,
            context,
            response,
            {
                "recommend_more": "Ще рекомендації \U0001F504",
                "recommend_end": "Завершити \U0001F6AA",
            },
        )

        chat_states[user_id] = "RECOMMEND"


# Command /talk
async def talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_states[user_id] = "TALK"

    await send_image(update, context, "talk")

    text = load_message("talk")

    await send_text_buttons(
        update,
        context,
        text,
        {
            "talk_cobain": "Курт Кобейн \U0001F3B8",
            "talk_queen": "Єлизавета II \U0001F451",
            "talk_tolkien": "Джон Толкін \U0001F4D6",
            "talk_nietzsche": "Фрідріх Ніцше \U0001F9E0",
            "talk_hawking": "Стівен Гокінг \U0001F52C",
        },
    )


async def talk_buttons_query_handler(
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
):
    if not update.callback_query:
        return

    await update.callback_query.answer()

    user_id = update.effective_user.id
    query = update.callback_query.data

    if chat_states.get(user_id) != "TALK":
        return

    if query == "talk_end":
        await start(update, context)
        return

    if query == "talk_cobain":
        prompt = load_prompt("talk_cobain")
    elif query == "talk_queen":
        prompt = load_prompt("talk_queen")
    elif query == "talk_tolkien":
        prompt = load_prompt("talk_tolkien")
    elif query == "talk_nietzsche":
        prompt = load_prompt("talk_nietzsche")
    elif query == "talk_hawking":
        prompt = load_prompt("talk_hawking")
    else:
        return

    gpt_services[user_id] = ChatGptService(
        credentials.GPT_API_KEY
    )
    gpt_services[user_id].set_prompt(prompt)

    await send_image(update, context, query)


# Command /quiz
async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_states[user_id] = "QUIZ"

    await send_image(update, context, "quiz")

    text = load_message("quiz")

    await send_text_buttons(
        update,
        context,
        text,
        {
            "quiz_prog": "Python \U0001F40D",
            "quiz_math": "Математика \U0001F4D0",
            "quiz_biology": "Біологія \U0001F9EC",
        },
    )


async def quiz_buttons_query_handler(
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
):
    if not update.callback_query:
        return

    await update.callback_query.answer()

    user_id = update.effective_user.id
    query = update.callback_query.data

    if chat_states.get(user_id) != "QUIZ":
        return

    if query == "quiz_more":
        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action=ChatAction.TYPING
        )

        response = await gpt_services[user_id].add_message("quiz_more")

        await send_text_buttons(
            update,
            context,
            response,
            {
                "quiz_more": "Ще питання \U0001F504",
                "quiz_change": "Змінити тему \U0001F500",
                "quiz_end": "Завершити \U0001F6AA",
            },
        )

    elif query == "quiz_change":
        await send_text_buttons(
            update,
            context,
            load_message("quiz"),
            {
                "quiz_prog": "Python \U0001F40D",
                "quiz_math": "Математика \U0001F4D0",
                "quiz_biology": "Біологія \U0001F9EC",
            },
        )

    elif query == "quiz_end":
        await start(update, context)

    elif query in ("quiz_prog", "quiz_math", "quiz_biology"):
        gpt_services[user_id] = ChatGptService(
            credentials.GPT_API_KEY
        )
        gpt_services[user_id].set_prompt(load_prompt("quiz"))

        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action=ChatAction.TYPING
        )

        response = await gpt_services[user_id].add_message(query)

        await send_text_buttons(
            update,
            context,
            response,
            {
                "quiz_more": "Ще питання \U0001F504",
                "quiz_change": "Змінити тему \U0001F500",
                "quiz_end": "Завершити \U0001F6AA",
            },
        )


# Command /translate
async def translate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_states[user_id] = "TRANSLATE_ORIGINAL"

    await send_text(
        update,
        context,
        "Якою мовою текст?",
    )


# Command /recommend
async def recommend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_states[user_id] = "RECOMMEND"

    await send_text(
        update,
        context,
        "Що саме ти хочеш, щоб я тобі порекомендував?",
    )


async def recommend_buttons_query_handler(
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
):
    if not update.callback_query:
        return

    await update.callback_query.answer()

    user_id = update.effective_user.id
    query = update.callback_query.data

    if chat_states.get(user_id) != "RECOMMEND":
        return

    if query == "recommend_more":
        service = recommend_services.get(user_id)

        if service is None:
            return

        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action=ChatAction.TYPING,
        )

        response = await service.add_message(
            "Give me more recommendations."
        )

        await send_text_buttons(
            update,
            context,
            response,
            {
                "recommend_more": "Ще рекомендації \U0001F504",
                "recommend_end": "Завершити \U0001F6AA",
            },
        )

    elif query == "recommend_end":
        chat_states[user_id] = "DEFAULT"
        recommend_services.pop(user_id, None)

        await start(update, context)


# GPT
chat_gpt = ChatGptService(credentials.GPT_API_KEY)

# Application
app = ApplicationBuilder().token(credentials.TELEGRAM_TOKEN).build()

# Command handlers
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("random", random))
app.add_handler(CommandHandler("talk", talk))
app.add_handler(CommandHandler("gpt", gpt))
app.add_handler(CommandHandler("quiz", quiz))
app.add_handler(CommandHandler("translate", translate))
app.add_handler(CommandHandler("recommend", recommend))

# Message handlers
app.add_handler(
    MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        plain_text_handler,
    )
)

# Callback query handlers
app.add_handler(
    CallbackQueryHandler(
        random_buttons_query_handler,
        pattern="^random_.*",
    )
)
app.add_handler(
    CallbackQueryHandler(
        talk_buttons_query_handler,
        pattern="^talk_.*",
    )
)
app.add_handler(
    CallbackQueryHandler(
        quiz_buttons_query_handler,
        pattern="^quiz_.*",
    )
)
app.add_handler(
    CallbackQueryHandler(
        recommend_buttons_query_handler,
        pattern="^recommend_.*",
    )
)

# Run bot
app.run_polling()