import telebot
from telebot import types
import subprocess
import os
import pyautogui
import psutil
import time
import cv2  
import imageio 
import numpy as np

# --- КОНФИГУРАЦИЯ ---
BOT_TOKEN = 'token'  # <--- ВСТАВЬ СВОЙ ТОКЕН
ALLOWED_USERS = [id]        # <--- ВСТАВЬ СВОЙ TELEGRAM ID
PC_NAME = PC"
DOWNLOADS_DIR = "PC_Downloads"     # Папка, куда бот будет сохранять файлы из чата

if not os.path.exists(DOWNLOADS_DIR):
    os.makedirs(DOWNLOADS_DIR)

bot = telebot.TeleBot(BOT_TOKEN)

def is_allowed(user_id):
    return user_id in ALLOWED_USERS

def main_menu():
    markup = types.ReplyKeyboardMarkup(row_width=3, resize_keyboard=True)
    markup.add(
        types.KeyboardButton("📊 Статус"),
        types.KeyboardButton("📸 Экран"),
        types.KeyboardButton("🎥 Веб-камера"),
        types.KeyboardButton("🎬 Запись GIF"),
        types.KeyboardButton("📂 Файлы"),
        types.KeyboardButton("⚙️ Процессы"),
        types.KeyboardButton("🔊 Звук"),
        types.KeyboardButton("🔌 Питание"),
        types.KeyboardButton("🚀 Запуск")
    )
    return markup

def notify_startup():
    for user in ALLOWED_USERS:
        try:
            bot.send_message(user, f"✅ Системный старт: [{PC_NAME}] в сети и готов к командам!", reply_markup=main_menu())
        except:
            pass

@bot.message_handler(commands=['start', 'menu'])
def send_welcome(message):
    if not is_allowed(message.from_user.id): return
    bot.send_message(message.chat.id, f"🤖 [{PC_NAME}] Главное меню:", reply_markup=main_menu())

@bot.message_handler(content_types=['document', 'photo'])
def handle_incoming_files(message):
    if not is_allowed(message.from_user.id): return
    
    try:
        if message.document:
            file_info = bot.get_file(message.document.file_id)
            file_name = message.document.file_name
        elif message.photo:
            file_info = bot.get_file(message.photo[-1].file_id)
            file_name = f"photo_{int(time.time())}.jpg"
            
        downloaded_file = bot.download_file(file_info.file_path)
        
        save_path = os.path.join(DOWNLOADS_DIR, file_name)
        with open(save_path, 'wb') as new_file:
            new_file.write(downloaded_file)
            
        bot.reply_to(message, f"✅ Файл сохранен на ПК: \n`{save_path}`", parse_mode='Markdown')
    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка загрузки: {e}")

@bot.message_handler(func=lambda message: True)
def handle_text(message):
    if not is_allowed(message.from_user.id): return
    text = message.text

    if text == "📊 Статус":
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory().percent
        disk = psutil.disk_usage('/').percent
        uptime = time.strftime("%H:%M:%S", time.gmtime(time.time() - psutil.boot_time()))
        
        msg = (f"🖥 *Статус ({PC_NAME})*\n\n"
               f"📈 CPU: {cpu}%\n"
               f"🧠 RAM: {ram}%\n"
               f"💾 Диск C: {disk}%\n"
               f"⏱ Uptime: {uptime}")
        bot.send_message(message.chat.id, msg, parse_mode='Markdown')

    elif text == "📸 Экран":
        try:
            bot.send_chat_action(message.chat.id, 'upload_photo')
            screenshot = pyautogui.screenshot()
            screenshot.save("temp_screen.png")
            with open("temp_screen.png", "rb") as photo:
                bot.send_photo(message.chat.id, photo, caption="Текущий экран")
            os.remove("temp_screen.png")
        except Exception as e:
            bot.send_message(message.chat.id, f"Ошибка: {e}")

    elif text == "🎥 Веб-камера":
        bot.send_message(message.chat.id, "Делаю снимок с камеры...")
        try:
            cap = cv2.VideoCapture(0) # 0 - дефолтная камера
            ret, frame = cap.read()
            if ret:
                cv2.imwrite('temp_cam.jpg', frame)
                with open('temp_cam.jpg', 'rb') as photo:
                    bot.send_photo(message.chat.id, photo, caption="Снимок с веб-камеры")
                os.remove('temp_cam.jpg')
            else:
                bot.send_message(message.chat.id, "❌ Не удалось получить доступ к камере.")
            cap.release()
        except Exception as e:
            bot.send_message(message.chat.id, f"Ошибка камеры: {e}")

    elif text == "🎬 Запись GIF":
        bot.send_message(message.chat.id, "Записываю 3 секунды экрана...")
        try:
            images = []
            for _ in range(30): 
                img = pyautogui.screenshot()
                img = img.resize((int(img.width/2), int(img.height/2))) 
                images.append(np.array(img))
                time.sleep(0.1)
            
            imageio.mimsave('temp_screen.gif', images, fps=10)
            with open('temp_screen.gif', 'rb') as gif:
                bot.send_animation(message.chat.id, gif, caption="Последние 3 секунды")
            os.remove('temp_screen.gif')
        except Exception as e:
            bot.send_message(message.chat.id, f"Ошибка создания GIF: {e}")

    elif text == "⚙️ Процессы":
        procs = [{'name': p.info['name'], 'cpu': p.info['cpu_percent']} for p in psutil.process_iter(['name', 'cpu_percent'])]
        top = sorted(procs, key=lambda x: x['cpu'] or 0, reverse=True)[:5]
        msg = "🔥 *Топ-5 процессов (CPU):*\n"
        for p in top:
            msg += f"- `{p['name']}` : {p['cpu']}%\n"
        bot.send_message(message.chat.id, msg, parse_mode='Markdown')

    elif text == "📂 Файлы":
        msg = (
            "Для навигации и скачивания используйте команды:\n\n"
            "`/ls [путь]` - список файлов (например `/ls C:/`)\n"
            "`/get [путь_к_файлу]` - скачать файл с ПК"
        )
        bot.send_message(message.chat.id, msg, parse_mode='Markdown')

    elif text == "🔊 Звук":
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("🔈 -10", callback_data="vol_down"),
            types.InlineKeyboardButton("🔊 +10", callback_data="vol_up"),
            types.InlineKeyboardButton("🔇 Mute/Unmute", callback_data="vol_mute")
        )
        bot.send_message(message.chat.id, "Управление громкостью:", reply_markup=markup)

    elif text == "🚀 Запуск":
        bot.send_message(message.chat.id, "Чтобы запустить программу, используйте команду:\n`/run [команда]`\nПример: `/run calc` или `/run notepad`", parse_mode='Markdown')

    elif text == "🔌 Питание":
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("😴 Сон", callback_data="pwr_sleep"),
            types.InlineKeyboardButton("🔄 Ребут", callback_data="pwr_reboot"),
            types.InlineKeyboardButton("🛑 Выключить", callback_data="pwr_off")
        )
        bot.send_message(message.chat.id, "⚠️ Выберите команду питания:", reply_markup=markup)

    elif text.startswith('/ls'):
        path = text.replace('/ls', '').strip() or '.'
        try:
            files = os.listdir(path)
            files_str = "\n".join(files[:30]) # Ограничение вывода
            bot.send_message(message.chat.id, f"📂 Папка `{path}`:\n```text\n{files_str}\n```", parse_mode='Markdown')
        except Exception as e:
            bot.send_message(message.chat.id, f"Ошибка: {e}")

    elif text.startswith('/get'):
        path = text.replace('/get', '').strip()
        if not path or not os.path.isfile(path):
            bot.send_message(message.chat.id, "Файл не найден. Укажите полный путь.")
            return
        try:
            bot.send_chat_action(message.chat.id, 'upload_document')
            with open(path, 'rb') as doc:
                bot.send_document(message.chat.id, doc)
        except Exception as e:
            bot.send_message(message.chat.id, f"Не удалось отправить файл: {e}")

    elif text.startswith('/run'):
        cmd = text.replace('/run', '').strip()
        if cmd:
            try:
                subprocess.Popen(cmd, shell=True)
                bot.send_message(message.chat.id, f"✅ Выполнено: `{cmd}`", parse_mode='Markdown')
            except Exception as e:
                bot.send_message(message.chat.id, f"Ошибка запуска: {e}")

@bot.callback_query_handler(func=lambda call: True)
def callback_inline(call):
    if not is_allowed(call.from_user.id): return

    if call.data == "vol_up":
        pyautogui.press('volumeup', presses=5)
        bot.answer_callback_query(call.id, "Громкость увеличена")
    elif call.data == "vol_down":
        pyautogui.press('volumedown', presses=5)
        bot.answer_callback_query(call.id, "Громкость уменьшена")
    elif call.data == "vol_mute":
        pyautogui.press('volumemute')
        bot.answer_callback_query(call.id, "Звук переключен")
    
    elif call.data == "pwr_sleep":
        bot.send_message(call.message.chat.id, "Ухожу в спящий режим...")
        os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
    elif call.data == "pwr_reboot":
        bot.send_message(call.message.chat.id, "Перезагрузка через 5 секунд...")
        os.system("shutdown /r /t 5")
    elif call.data == "pwr_off":
        bot.send_message(call.message.chat.id, "Выключение через 5 секунд...")
        os.system("shutdown /s /t 5")

if __name__ == '__main__':
    print(f"[{PC_NAME}] Bot initialized. Starting polling...")
    notify_startup()
    bot.infinity_polling(timeout=10, long_polling_timeout=5)