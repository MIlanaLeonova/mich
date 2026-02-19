import telebot
from telebot import types
import time
import requests
import sqlite3
from telegram_bot_calendar import DetailedTelegramCalendar, LSTEP
from datetime import datetime

bot = telebot.TeleBot('8567417092:AAHwXiyMVRcOT-ZbbvWOuRWKQhCMRaOej9w')
admin = 879759226
admin1 = 7959758742

# База данных
def init_db():
    conn = sqlite3.connect('migrebot.db')
    cur = conn.cursor()

    # Таблица симптомов
    cur.execute('''
    CREATE TABLE IF NOT EXISTS headache_recording (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,    
    date TEXT,
    time TEXT,
    pain_level INTEGER,
    symptoms TEXT,    
    triggers TEXT,
    medicines TEXT,
    notes TEXT
    )
    ''')

    conn.commit()
    cur.close()
    conn.close()

@bot.message_handler(commands=['start'])
def start(message):
    if message.from_user.id == admin or message.from_user.id == admin1:
        init_db()
        show_main_menu(message)
    else:
        bot.send_message(message.chat.id, 'https://pin.it/4KrLpiKIh')

# Создаем меню  с кнопками
def show_main_menu(message):
    # resize_keyboard=True - это кнопки  подстроются под размер экрана
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    btn1 = types.KeyboardButton('Календарь')
    btn2 = types.KeyboardButton('Запись в дневник')
    btn3 = types.KeyboardButton('Статистика')
    markup.add(btn1, btn2, btn3)
    bot.send_message(message.chat.id, 'Привет, Миланочка. Выбери действие:', reply_markup=markup)



#создаю каллендарь
@bot.message_handler(func=lambda message: message.text == 'Календарь')
def calendar_command(message):
    calendar, step = DetailedTelegramCalendar().build()
    #{LSTEP[step]} - выбор шага, типо год, месяц и тд
    bot.send_message(message.chat.id, f'Выбери {LSTEP[step]}', reply_markup=calendar)


#обработка кнопок
@bot.callback_query_handler(func=DetailedTelegramCalendar.func())
def cal(callback):
    result, key, step = DetailedTelegramCalendar().process(callback.data)
    # выбор года, месяца и дня
    if not result and key:
        bot.edit_message_text(f'Выбери {LSTEP[step]}',callback.message.chat.id, callback.message.message_id, reply_markup=key)

    #когда выбор сделан
    elif result:
        selected_date =str(result).split()[0]
        bot.edit_message_text(f'Ты выбрала: {selected_date}', callback.message.chat.id, callback.message.message_id)

        conn = sqlite3.connect('migrebot.db')
        cur = conn.cursor()

        # под ? подставлются данные автоматически из нашей базы данных
        cur.execute('SELECT * FROM headache_recording WHERE user_id = ? AND date = ?',(callback.from_user.id, selected_date))
        # fetchone - получаем строку из результата запроса, update: будем получать все записи
        record = cur.fetchall()
        cur.close()
        conn.close()

        if record:
            for record in record:
                show_record(callback.message, record)
        else:
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton('Создать запись', callback_data=f'create_record_{selected_date}'))
            bot.send_message(callback.message.chat.id, f'На {selected_date} нет записей. Хотите создать?', reply_markup=markup)


def show_record(message, record):
    record_text = f'Дата: {record[2]}\n'
    record_text += f'Время: {record[3]}\n'
    record_text += f'Уровень боли: {record[4]}\n'
    record_text += f'Симптомы: {record[5]}\n'
    record_text += f'Триггеры: {record[6]}\n'
    record_text += f'Лекарства: {record[7]}\n'
    record_text += f'Заметки: {record[8]}\n'

    bot.send_message(message.chat.id, record_text)


@bot.callback_query_handler(func=lambda call: call.data.startswith('create_record_'))
def create_record_callback(call):
    #делаем красивую дату
    date = call.data.replace('create record_', '')
    bot.delete_message(call.message.chat.id, call.message.message_id)
    bot.send_message(call.message.chat.id, f'Создаем запись на {date}. Оцени уровень боли от 1 до 10:')
    bot.register_next_step_handler(call.message, record_pain_level, date)


def record_pain_level(message, date):
    try:
        pain_level = int(message.text.strip())
        if 1 <= pain_level <= 10:
            bot.send_message(message.chat.id, 'Опиши симптомы:')
            bot.register_next_step_handler(message, record_symptoms, date, pain_level)
        else:
            bot.send_message(message.chat.id, 'Введи число от 1 до 10:')
            bot.register_next_step_handler(message, record_pain_level, date)
    except ValueError:
        bot.send_message(message.chat.id, 'Введи число от 1 до 10:')
        bot.register_next_step_handler(message, record_pain_level, date)


def record_symptoms(message, date, pain_level):
    symptoms = message.text.strip()
    bot.send_message(message.chat.id, 'Что вызвало головную боль?')
    bot.register_next_step_handler(message, record_medications, date, pain_level, symptoms)


def record_medications(message, date, pain_level, symptoms):
    triggers = message.text.strip()
    bot.send_message(message.chat.id, 'Какие лекарства принимала?')
    bot.register_next_step_handler(message, record_note, date, pain_level, symptoms, triggers)


def record_note(message, date, pain_level, symptoms, triggers):
    medications = message.text.strip()
    bot.send_message(message.chat.id, 'Доп. заметка:')
    bot.register_next_step_handler(message, save_record, date, pain_level, symptoms, triggers, medications)


def save_record(message, date, pain_level, symptoms, triggers, medications):
    notes = message.text.strip()

#добавила время записи
    current_time = datetime.now().strftime('%H:%M')

    conn = sqlite3.connect('migrebot.db')
    cur = conn.cursor()

    cur.execute('''
    INSERT INTO headache_recording (user_id, date, time, pain_level, symptoms, triggers, medicines, notes)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (message.from_user.id, date, current_time, pain_level, symptoms, triggers, medications, notes))

    conn.commit()
    cur.close()
    conn.close()

    bot.send_message(message.chat.id, 'Запись сохранена!')
    show_main_menu(message)


@bot.message_handler(func=lambda message: message.text == 'Запись в дневник')
def record_today(message):
    today = datetime.today().strftime('%Y-%m-%d')

    conn = sqlite3.connect('migrebot.db')
    cur = conn.cursor()
    cur.execute('SELECT * FROM headache_recording WHERE user_id = ? AND date = ?',(message.from_user.id, today))
    record = cur.fetchall()
    cur.close()
    conn.close()

    if record:
        for record in record:
            show_record(message, record)
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
        markup.add('Да', "Нет")
        bot.send_message(message.chat.id, f'У тебя уже есть запись на сегодня ({today}). Хочешь создать еще одну?', reply_markup=markup)
        bot.register_next_step_handler(message, create_another, today)

    else:
        bot.send_message(message.chat.id, f'Создаем запись на сегодня ({today}). Оцени уровень боли от 1 до 10:')
        bot.register_next_step_handler(message, record_pain_level, today)

def create_another(message, today):
    if message.text == 'Да':
        markup = types.ReplyKeyboardRemove()
        bot.send_message(message.chat.id, 'Оцени уровень боли от 1 до 10', reply_markup=markup)
        bot.register_next_step_handler(message, record_pain_level, today)
    else:
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add('Запись в дневник')
        markup.add('Календарь')
        markup.add('Статистика')
        bot.send_message(message.chat.id, 'Оставляем текущую запись', reply_markup=markup)


#показываем статистику
@bot.message_handler(func=lambda message: message.text == 'Статистика')
def show_statistics(message):
    conn = sqlite3.connect('migrebot.db')
    cur = conn.cursor()

    cur.execute('SELECT COUNT(*) FROM headache_recording WHERE user_id = ?', (message.from_user.id,))
    total_records = cur.fetchone()[0]

    if total_records == 0:
        bot.send_message(message.chat.id, 'У тебя пока нет записей')
        cur.close()
        conn.close()
        return

    cur.execute('SELECT triggers FROM headache_recording WHERE user_id = ?', (message.from_user.id,))
    all_triggers = cur.fetchall()
    # пустой словарь для подсчета триггеров
    trigger_dict = {}

    #считаем триггеры
    for trigger_row in all_triggers:
        triggers = trigger_row[0].split(',')
        for trigger in triggers:
            trigger = trigger.strip()
            if trigger and trigger.lower() != 'нет':
                if trigger in trigger_dict:
                    trigger_dict[trigger] += 1
                else:
                    trigger_dict[trigger] = 1

    # сортируем топ-3
    top_triggers = sorted(trigger_dict.items(), key=lambda x: x[1], reverse=True)[:3]

    cur.close()
    conn.close()

    stats_text = 'Статистика головной боли:\n\n'
    stats_text += f'Всего записей: {total_records}\n\n'

    if top_triggers:
        stats_text += 'Частые триггеры:\n'
        for trigger, count in top_triggers:
            stats_text += f'- {trigger}: {count} раз\n'

    bot.send_message(message.chat.id, stats_text)

@bot.message_handler(commands=['delete'])
def del_note(message):
    today = datetime.today().strftime('%Y-%m-%d')

    conn = sqlite3.connect('migrebot.db')
    cur = conn.cursor()
    #проверка есть ли запись в базе
    cur.execute('SELECT * FROM headache_recording WHERE user_id = ? AND date = ?',(message.from_user.id, today))
    record = cur.fetchone()

    if record:
        cur.execute('DELETE FROM headache_recording WHERE user_id = ? AND date = ?',(message.from_user.id, today))
        conn.commit()
        bot.send_message(message.chat.id, f'Запись от {today} удалена!')
    else:
        bot.send_message(message.chat.id, 'На {today} нет записей для удаления')

    cur.close()
    conn.close()

# Обработчик ошибок
while True:
    try:
        init_db()
        bot.polling(none_stop=True)
    except requests.exceptions.ConnectionError:
        print('Ошибка соединения')
        time.sleep(15)
    except Exception as e:
        print(f'Ошибка: {e}')
        time.sleep(15)