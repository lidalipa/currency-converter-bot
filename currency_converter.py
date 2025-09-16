from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, InlineQueryResultArticle, InputTextMessageContent
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters, InlineQueryHandler
import asyncio
from requests import get
from pprint import PrettyPrinter

BASE_URL = "http://data.fixer.io/api/"
API_KEY = "bf60d93005ef68e8c67b45e4981e88ff"

printer = PrettyPrinter()

def get_currencies():
    endpoint = f"symbols?access_key={API_KEY}"
    url = BASE_URL + endpoint
    data = get(url).json()['symbols']

    data = list(data.items())
    data.sort()

    return data

def print_currencies(currencies):
    for code, name in currencies:
        print(f"{code} - {name}")



def exchange_rate(currency1, currency2):
    endpoint = f"latest?access_key={API_KEY}&base=EUR"
    url = BASE_URL + endpoint
    data = get(url).json()

    rates = data['rates']

    if len(data) == 0:
        print('Invalid currencies')
        return
    
    rate = rates[currency2] / rates[currency1]
    print(f"{currency1} -> {currency2} = {rate:.4f}")
    
    return rate

def convert(currency1, currency2, amount):
    rate = exchange_rate(currency1, currency2)
    if rate is None:
        return
    
    try:
        amount = float(amount)
    except:
        print("Invalid amount")
        return
    
    converted_amount = rate * amount
    print(f"{amount} {currency1} is equal to {currency2} = {converted_amount:.4f} {currency2}")
    return converted_amount

TELEGRAM_TOKEN = "8430079596:AAF_979h8gyMGACvNM-qAxl6YrX5UMxHppE"

user_state = {}

# Устанавливаем меню команд
async def set_bot_commands(application):
    from telegram import BotCommand
    commands = [
        BotCommand("start", "Запустить бота"),
        BotCommand("list", "Список валют"),
        BotCommand("convert", "Конвертировать валюту"),
        BotCommand("rate", "Узнать курс")
    ]
    await application.bot.set_my_commands(commands)

# Обработчик команды /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_text = """
💰 *Конвертер валют* 💰

Доступные команды:
/start - начать работу
/list - список валют
/convert - конвертировать валюту
/rate - узнать курс

Просто отправьте мне команду!
    """
    await update.message.reply_text(welcome_text, parse_mode='Markdown')

#Список валют
async def list_currencies(update: Update, context: ContextTypes.DEFAULT_TYPE):
    currencies = get_currencies()
    
    for i in range(0, len(currencies), 20):
        chunk = currencies[i:i+20]
        message = "\n".join([f"{code} - {name}" for code, name in chunk])
        await update.message.reply_text(f"Список валют (часть {i//20 + 1}):\n{message}")

# Начать процесс конвертации
async def start_convert(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_state[user_id] = {'step': 'waiting_currency_from'}
    
    await update.message.reply_text(
        "Введите код валюты, ИЗ которой конвертировать (например: USD):",
        reply_markup=ReplyKeyboardRemove()
    )

# Начать процесс получения курса
async def start_rate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_state[user_id] = {'step': 'waiting_rate_currency1'}
    
    await update.message.reply_text(
        "Введите код первой валюты (например: USD):",
        reply_markup=ReplyKeyboardRemove()
    )

# Обработка сообщений
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text.upper().strip()
    
    if user_id not in user_state:
        await update.message.reply_text("Используйте команды: /start, /list, /convert, /rate")
        return
    
    state = user_state[user_id]
    
    if state['step'] == 'waiting_currency_from':
        state['currency_from'] = text
        state['step'] = 'waiting_amount'
        await update.message.reply_text("Введите сумму для конвертации:")
    
    elif state['step'] == 'waiting_amount':
        state['amount'] = text
        state['step'] = 'waiting_currency_to'
        await update.message.reply_text("Введите код валюты, В которую конвертировать (например: EUR):")
    
    elif state['step'] == 'waiting_currency_to':
        state['currency_to'] = text
        result = convert(state['currency_from'], state['currency_to'], state['amount'])
        
        if result is None:
            await update.message.reply_text("❌ Ошибка конвертации. Проверьте коды валют.")
        else:
            await update.message.reply_text(
                f"💱 Результат конвертации:\n"
                f"{state['amount']} {state['currency_from']} = "
                f"{result:.2f} {state['currency_to']}"
            )
        del user_state[user_id]
    
    elif state['step'] == 'waiting_rate_currency1':
        state['currency1'] = text
        state['step'] = 'waiting_rate_currency2'
        await update.message.reply_text("Введите код второй валюты (например: EUR):")
    
    elif state['step'] == 'waiting_rate_currency2':
        state['currency2'] = text
        rate = exchange_rate(state['currency1'], state['currency2'])
        
        if rate is None:
            await update.message.reply_text("❌ Ошибка получения курса. Проверьте коды валют.")
        else:
            await update.message.reply_text(
                f"📊 Курс обмена:\n"
                f"1 {state['currency1']} = {rate:.4f} {state['currency2']}"
            )
        del user_state[user_id]

 # Обработка ошибок
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print(f"Ошибка: {context.error}")
    await update.message.reply_text("❌ Произошла ошибка. Попробуйте позже.")

def main():
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    
    # Добавляем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("list", list_currencies))
    application.add_handler(CommandHandler("convert", start_convert))
    application.add_handler(CommandHandler("rate", start_rate))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_error_handler(error_handler)

    print("Бот запущен...")
    application.run_polling()

if __name__ == "__main__":
    main()