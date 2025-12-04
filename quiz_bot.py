# --- quiz_bot.py (ФИНАЛЬНЫЙ, ПРОСТОЙ КОД ДЛЯ ЗАПУСКА) ---
# -*- coding: utf-8 -*- 
import re
import os 
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler

# =================================================================
# 1. КОНФИГУРАЦИЯ
# =================================================================

# ТОКЕН БУДЕТ ПОЛУЧЕН ИЗ ПЕРЕМЕННОЙ ОКРУЖЕНИЯ RAILWAY
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN") 

# 1.2. ID ваших каналов
CHANNEL_MAP = {
    'bio': "@biologya_ubt_kz",
    'histnew': "@tarihnew",
    'dzht': "@dzht_ubt",
    'nagyzubt': "@ubt_nagyz",
    'geo': "@ubt_geographya",
    'kztarih': "@ubtkzhistory",
    'ubtdaiyndyk': "@ubt_daiyndyqqa",
    'grantubt': "@grant_ubt_25",
    'ubt140': "@nagyz_ubt",
    'tarihbasty': "@tarih_ubt_kz", 
    'ubtqaz': "@ubt_qaz",
    'bionew': "@biologya_ubt", 
    'dzhtnew': "@dzht_ubt_kz",  
    'sozdik': "@kzengsozdik"    
}

# 1.3. ЮЗЕРНЕЙМЫ АДМИНОВ
ADMIN_USERNAMES = [
    "@ubtadmin2026",
    "@leonthist"
]

# =================================================================
# 2. ФУНКЦИИ БОТА (ЛОГИКА)
# =================================================================

def parse_quiz_text(text):
    """Парсит текст викторины."""
    quizzes = []
    text = text.replace('\ufeff', '').replace('\u200b', '').strip() 
    clean_text = re.sub(r'[\s\n]{2,}', '\n\n', text)
    questions = re.split(r'\n\n', clean_text)
    
    for q_block in questions:
        if not q_block.strip(): continue
        
        lines = [line.strip() for line in q_block.strip().split('\n') if line.strip()]
        if not lines or len(lines) < 2: continue
        
        question = lines[0].strip() 
        options = []
        correct_option_id = -1
        
        for line in lines[1:]:
            option_clean = re.sub(r'^[A-DА-Д]\)\s*', '', line, flags=re.IGNORECASE).strip()
            
            if not option_clean: continue 
            
            is_correct = '+' in option_clean
            option_text = option_clean.replace('+', '').strip()
            
            if not option_text: continue
            
            if is_correct:
                correct_option_id = len(options) 
            
            options.append(option_text)
            
        if options and correct_option_id != -1 and correct_option_id < len(options) and len(options) >= 2:
            quizzes.append({
                'question': question,
                'options': options[:10], 
                'correct_option_id': correct_option_id
            })
            
    return quizzes

async def start(update: Update, context):
    """Обработчик команды /start."""
    await update.message.reply_text(
        "👋 Бот готов к работе. Инструкция:\n\n"
        "1. Введите команду **/send**.\n"
        "2. Выберите канал с помощью кнопки.\n"
        "3. **Отправьте ОДНИМ сообщением** весь блок теста (формат: ответ с '+')."
    )

async def send_start_keyboard(update: Update, context):
    """Обработчик команды /send."""
    user_username = update.effective_user.username
    if not user_username or not any(username.lower() == f'@{user_username}'.lower() for username in ADMIN_USERNAMES):
        await update.message.reply_text("❌ Доступ запрещен.")
        return
        
    keyboard = []
    current_row = []
    sorted_keys = sorted(CHANNEL_MAP.keys())

    for key in sorted_keys:
        button = InlineKeyboardButton(key.upper(), callback_data=f"select_{key}")
        current_row.append(button)
        
        if len(current_row) == 3:
            keyboard.append(current_row)
            current_row = []
    
    if current_row:
        keyboard.append(current_row)

    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "⬇️ **Выберите канал для отправки викторины:**",
        reply_markup=reply_markup
    )
    
async def button_callback(update: Update, context):
    """Обработчик нажатия кнопок (выбора канала)."""
    query = update.callback_query
    await query.answer()

    data = query.data
    
    if context.user_data is None: context.user_data = {}

    if data.startswith("select_"):
        channel_key = data.split("_")[1]
        
        if channel_key in CHANNEL_MAP:
            target_channel = CHANNEL_MAP[channel_key]
            context.user_data['target_channel'] = target_channel
            
            await query.edit_message_text(
                f"✅ Выбран канал **{channel_key.upper()}** ({target_channel}). Бот готов.\n"
                "**Теперь отправьте мне ОДНИМ сообщением ВЕСЬ блок теста.**"
            )
        else:
            await query.edit_message_text("❌ Ошибка: Неизвестный канал.")

async def send_quiz_text(update: Update, context):
    """Отправляет викторину в выбранный канал."""

    if context.user_data is None: context.user_data = {}
    
    if 'target_channel' not in context.user_data:
        await update.message.reply_text("❌ Ошибка: Сначала выберите канал, используя команду /send!")
        return
        
    target_channel = context.user_data['target_channel']
    text = update.message.text
    quizzes = parse_quiz_text(text)

    if not quizzes:
        await update.message.reply_text("❌ Не удалось распознать текст викторины. Проверьте формат.")
        return
        
    success_count = 0
    total_quizzes = len(quizzes)
    
    for i, quiz in enumerate(quizzes):
        try:
            await context.bot.send_poll(
                chat_id=target_channel,
                question=quiz['question'],
                options=quiz['options'],
                is_anonymous=True, 
                type='quiz', 
                correct_option_id=quiz['correct_option_id'],
                allows_multiple_answers=False
            )
            success_count += 1
        except Exception as e:
            print(f"ОШИБКА ПУБЛИКАЦИИ вопроса #{i + 1}: {e}")
            await update.message.reply_text(f"⚠️ Не удалось опубликовать вопрос **#{i + 1}** из {total_quizzes} из-за ошибки: {e}")
            
    
    if success_count == total_quizzes:
        await update.message.reply_text(f"✅ Успешно опубликовано **{success_count}** викторин в канал **{target_channel}**!")
    elif success_count > 0:
        await update.message.reply_text(f"✅ Частично опубликовано **{success_count}** из **{total_quizzes}** викторин. Смотрите предупреждения выше.")
    else:
        await update.message.reply_text("❌ Не удалось опубликовать ни одной викторины.")
        
    if 'target_channel' in context.user_data:
        del context.user_data['target_channel']


def main():
    """Основная функция, запускающая бота."""
    if not TOKEN:
        print("ОШИБКА: Переменная окружения TELEGRAM_BOT_TOKEN не установлена. Бот не может быть запущен.")
        return

    # !!! СТАНДАРТНЫЙ ЗАПУСК, КОТОРЫЙ РАБОТАЕТ В RAILWAY !!!
    application = Application.builder().token(TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("send", send_start_keyboard))
    application.add_handler(CallbackQueryHandler(button_callback))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, send_quiz_text))

    print("Бот запущен...")
    application.run_polling()

if __name__ == '__main__':
    main()
