from telegram import Update
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, ContextTypes, CommandHandler, MessageHandler
from telegram.ext import filters

from gpt import ChatGptService
from util import (load_message, send_text, send_image, show_main_menu,
                  default_callback_handler, load_prompt, send_text_buttons)

import credentials

chat_states = {}
gpt_services = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    chat_states[update.effective_user.id] = "DEFAULT"
    print(chat_states)

    text = load_message('main')
    await send_image(update, context, 'main')
    await send_text(update, context, text)
    await show_main_menu(update, context, {
        'start': 'Головне меню',
        'random': 'Дізнатися випадковий цікавий факт 🧠',
        'gpt': 'Задати питання чату GPT 🤖',
        'talk': 'Поговорити з відомою особистістю 👤',
        'quiz': 'Взяти участь у квізі ❓'
        # Додати команду в меню можна так:
        # 'command': 'button text'

    })


async def random(update: Update, context: ContextTypes.DEFAULT_TYPE):

    chat_states[update.effective_user.id] = "RANDOM"
    print(chat_states)

    await send_image(update, context, 'random')
    text = load_message('random')
    await send_text(update, context, text)

    prompt = load_prompt('random')

    answer = await chat_gpt.send_question(prompt, "Дай факт")
    await send_text_buttons(update, context, answer,{
        "random_end": "Закінчити",
        "random_more": "Хочу ще факт"
    })


async def random_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = chat_states[update.effective_user.id]
    if not update.callback_query :
        return
    if state != "RANDOM":
        return

    if update.callback_query.data == "random_end":
        await start(update, context)
    elif update.callback_query.data == "random_more":
        await random(update, context)


# Команда /gpt
async def gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_states[update.effective_user.id] = "GPT"
    await send_image(update, context, "gpt")
    await send_text(update, context, load_message("gpt"))
    gpt_services[update.effective_user.id] = ChatGptService(credentials.GPT_API_KEY)


async def plain_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if chat_states[update.effective_user.id] == "GPT":
        response = await gpt_services[update.effective_user.id].add_message(update.message.text)
        await send_text(update, context, response)

# Додаємо команду /talk
async def talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_image(update, context, 'talk')

    text = load_message('talk')

    await send_text_buttons(update, context, text, {
        "talk_cobain": "Курт Кобейн \U0001F3B8",
        "talk_queen": "Єлизавета II \U0001F451",
        "talk_tolkien": "Джон Толкін \U0001F4D6",
        "talk_nietzsche": "Фрідріх Ніцше \U0001F9E0",
        "talk_hawking": "Стівен Гокінг \U0001F52C"
    })


async def talk_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.callback_query:
        return

    await update.callback_query.answer()

    query = update.callback_query.data

    if query == "talk_end":
        context.user_data['talk_active'] = False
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

    chat_gpt.set_prompt(prompt)

    context.user_data['talk_active'] = True
    await send_image(update, context, query)


async def talk_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get('talk_active'):
        return

    user_message = update.message.text

    answer = await chat_gpt.add_message(user_message)

    await send_text_buttons(update, context, answer, {
        "talk_end": "Закінчити"
    })

chat_gpt = ChatGptService(credentials.GPT_API_KEY)
app = ApplicationBuilder().token(credentials.TELEGRAM_TOKEN).build()

# Зареєструвати обробник команди можна так:
app.add_handler(CommandHandler('start', start))
app.add_handler(CommandHandler('random', random))
app.add_handler(CommandHandler('talk', talk))
app.add_handler(CommandHandler('gpt', gpt))

app.add_handler(MessageHandler(filters.TEXT, plain_text_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, talk_message_handler))

# Зареєструвати обробник колбеку можна так:
app.add_handler(CallbackQueryHandler(random_buttons_query_handler, pattern='^random_.*'))
app.add_handler(CallbackQueryHandler(talk_buttons_query_handler, pattern='^talk_.*'))
# app.add_handler(CallbackQueryHandler(default_callback_handler))
app.run_polling()
