import telebot
import subprocess
import os
import zipfile
import tempfile
import shutil
from telebot import types
import time
from datetime import datetime, timedelta
import psutil
import sqlite3
import json
import logging
import signal
import threading
import subprocess
import time
import sys
import re
import sys
import atexit
import requests 
from flask import Flask
from threading import Thread
import groq
from pymongo import MongoClient
import cpuinfo
import platform
from uuid import uuid4

# ========== FLASK KEEP ALIVE ==========
app = Flask('')

@app.route('/')
def home():
    return "I'am Atx File Host"

def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True
    t.start()
    print("Flask Keep-Alive server started.")
# ========== END FLASK ==========

# ========== CONFIGURATION ==========
TOKEN = '8598023097:AAHO3WG0YFFCSfhMn8top4c-bb4TejD6fXU'
OWNER_ID = 7256249859
ADMIN_ID = 7256249859
YOUR_USERNAME = '@hammmers'
UPDATE_CHANNEL = 'https://t.me/hosrseting'

# GROQ API Configuration
GROQ_API_KEY = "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"
GROQ_MODEL = "llama-3.1-8b-instant"

# MongoDB Configuration
MONGO_URL = "mongodb+srv://aarubhakar302:effOLpfZ0awCjQxz@cluster0.byhbxty.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"
MONGO_DB_NAME = "bot_host_db"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_BOTS_DIR = os.path.join(BASE_DIR, 'upload_bots')
IROTECH_DIR = os.path.join(BASE_DIR, 'inf')
DATABASE_PATH = os.path.join(IROTECH_DIR, 'bot_data.db')

FREE_USER_LIMIT = 20
install_cooldown = {}  # user_id: last_time
INSTALL_DELAY = 300    # 5 minutes
SUBSCRIBED_USER_LIMIT = 15
ADMIN_LIMIT = 99999
OWNER_LIMIT = float('inf')

os.makedirs(UPLOAD_BOTS_DIR, exist_ok=True)
os.makedirs(IROTECH_DIR, exist_ok=True)

bot = telebot.TeleBot(TOKEN)

bot_scripts = {}
user_subscriptions = {}
user_files = {}
active_users = set()
admin_ids = {ADMIN_ID, OWNER_ID}
bot_locked = False

# MongoDB Client
mongo_client = None
mongo_db = None
mongo_users = None

try:
    mongo_client = MongoClient(MONGO_URL)
    mongo_db = mongo_client[MONGO_DB_NAME]
    mongo_users = mongo_db["users"]
    mongo_users.create_index("user_id", unique=True)
    print("✅ MongoDB connected successfully")
except Exception as e:
    print(f"❌ MongoDB connection error: {e}")
    mongo_client = None

# GROQ Client
groq_client = None
if GROQ_API_KEY:
    try:
        groq_client = groq.Client(api_key=GROQ_API_KEY)
        print("✅ GROQ API initialized")
    except Exception as e:
        print(f"❌ GROQ API error: {e}")
        groq_client = None

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ========== BUTTON LAYOUTS ==========
COMMAND_BUTTONS_LAYOUT_USER_SPEC = [
    ["🔰 ᴄᴏɴᴛᴀᴄᴛ ᴏᴡɴᴇʀ 🔰"],
    ["📁 ᴜᴘʟᴏᴀᴅ ꜰɪʟᴇꜱ", "📔 ᴄʜᴇᴄᴋ ꜰɪʟᴇꜱ"],
    ["⚡ ʙᴏᴛ ꜱᴘᴇᴇᴅ", "📊 ꜱᴛᴀᴛɪꜱᴛɪᴄꜱ"],
    ["💻 ᴀɪ ᴀꜱꜱɪꜱᴛᴀɴᴛ"],
    ["🍁 ᴜᴘᴅᴀᴛᴇꜱ ᴄʜᴀɴɴᴇʟ 🍁"]
]

ADMIN_COMMAND_BUTTONS_LAYOUT_USER_SPEC = [
    ["🔰 ᴄᴏɴᴛᴀᴄᴛ ᴏᴡɴᴇʀ 🔰"],
    ["📁 ᴜᴘʟᴏᴀᴅ ꜰɪʟᴇꜱ", "📔 ᴄʜᴇᴄᴋ ꜰɪʟᴇꜱ"],
    ["⚡ ʙᴏᴛ ꜱᴘᴇᴇᴅ", "📊 ꜱᴛᴀᴛɪꜱᴛɪᴄꜱ"],
    ["💻 ᴀɪ ᴀꜱꜱɪꜱᴛᴀɴᴛ", "👥 ᴜꜱᴇʀꜱ ʟɪꜱᴛ"],
    ["🎫 ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴꜱ", "📢 ʙʀᴏᴀᴅᴄᴀꜱᴛ"],
    ["🔐 ʟᴏᴄᴋ ʙᴏᴛ", "🚀 ʀᴜɴ ᴀʟʟ ꜱᴄʀɪᴘᴛꜱ"],
    ["😎 ᴀᴅᴍɪɴ ᴘᴀɴᴇʟ", "🍁 ᴜᴘᴅᴀᴛᴇꜱ ᴄʜᴀɴɴᴇʟ 🍁"]
]

# ========== DATABASE SETUP ==========
def init_db():
    logger.info(f"Initializing database at: {DATABASE_PATH}")
    try:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS subscriptions
                     (user_id INTEGER PRIMARY KEY, expiry TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS user_files
                     (user_id INTEGER, file_name TEXT, file_type TEXT,
                      PRIMARY KEY (user_id, file_name))''')
        c.execute('''CREATE TABLE IF NOT EXISTS active_users
                     (user_id INTEGER PRIMARY KEY)''')
        c.execute('''CREATE TABLE IF NOT EXISTS admins
                     (user_id INTEGER PRIMARY KEY)''')
        c.execute('INSERT OR IGNORE INTO admins (user_id) VALUES (?)', (OWNER_ID,))
        if ADMIN_ID != OWNER_ID:
            c.execute('INSERT OR IGNORE INTO admins (user_id) VALUES (?)', (ADMIN_ID,))
        conn.commit()
        conn.close()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.error(f"⚠️ Database initialization error: {e}", exc_info=True)

def load_data():
    logger.info("Loading data from database...")
    try:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()

        c.execute('SELECT user_id, expiry FROM subscriptions')
        for user_id, expiry in c.fetchall():
            try:
                user_subscriptions[user_id] = {'expiry': datetime.fromisoformat(expiry)}
            except ValueError:
                logger.warning(f"⚠️ Invalid expiry date for user {user_id}: {expiry}")

        c.execute('SELECT user_id, file_name, file_type FROM user_files')
        for user_id, file_name, file_type in c.fetchall():
            if user_id not in user_files:
                user_files[user_id] = []
            user_files[user_id].append((file_name, file_type))

        c.execute('SELECT user_id FROM active_users')
        active_users.update(user_id for (user_id,) in c.fetchall())

        c.execute('SELECT user_id FROM admins')
        admin_ids.update(user_id for (user_id,) in c.fetchall())

        conn.close()
        logger.info(f"Data loaded: {len(active_users)} users, {len(user_subscriptions)} subscriptions, {len(admin_ids)} admins.")
    except Exception as e:
        logger.error(f"⚠️ Error loading data: {e}", exc_info=True)

init_db()
load_data()

# ========== MongoDB FUNCTIONS ==========
def save_user_to_mongo(user_data):
    if mongo_users is None:
        return
    try:
        user_data['last_seen'] = datetime.now()
        user_data['updated_at'] = datetime.now()
        mongo_users.update_one(
            {'user_id': user_data['user_id']},
            {'$set': user_data},
            upsert=True
        )
    except Exception as e:
        logger.error(f"MongoDB save error: {e}")

def get_user_from_mongo(user_id):
    if mongo_users is None:
        return None
    try:
        return mongo_users.find_one({'user_id': user_id})
    except Exception as e:
        logger.error(f"MongoDB get error: {e}")
        return None

def get_all_users_from_mongo():
    if mongo_users is None:
        return []
    try:
        return list(mongo_users.find({}, {'_id': 0}))
    except Exception as e:
        logger.error(f"MongoDB get all error: {e}")
        return []

def get_total_users_count():
    if mongo_users is None:
        return len(active_users)
    try:
        return mongo_users.count_documents({})
    except:
        return len(active_users)

# ========== GROQ AI FUNCTIONS ==========
def ask_groq_ai(question, context=""):
    if not groq_client:
        return "❌ AI Assistant is currently unavailable. Please try again later."
    
    try:
        prompt = f"""You are an advanced AI assistant for a Telegram bot hosting platform.
        Your name is Atx AI, created by Vishal.
        
        Context: {context}
        
        User Question: {question}
        
        Provide helpful, accurate, and concise response. If it's about coding, provide code examples.
        If it's about bot hosting, explain clearly. Be friendly and professional.
        """
        
        response = groq_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": "You are Atx AI, a helpful assistant for Telegram bot hosting."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000
        )
        
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"GROQ AI error: {e}")
        return f"❌ AI Error: {str(e)}"

# ========== SYSTEM MONITOR FUNCTIONS ==========
def get_system_stats():
    try:
        # CPU Usage
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        
        # Memory
        memory = psutil.virtual_memory()
        memory_total = memory.total / (1024 ** 3)  # GB
        memory_used = memory.used / (1024 ** 3)    # GB
        memory_percent = memory.percent
        
        # Disk
        disk = psutil.disk_usage('/')
        disk_total = disk.total / (1024 ** 3)      # GB
        disk_used = disk.used / (1024 ** 3)        # GB
        disk_percent = disk.percent
        
        # Network
        net_io = psutil.net_io_counters()
        bytes_sent = net_io.bytes_sent / (1024 ** 2)  # MB
        bytes_recv = net_io.bytes_recv / (1024 ** 2)  # MB
        
        # CPU Info
        cpu_info_data = cpuinfo.get_cpu_info()
        cpu_brand = cpu_info_data.get('brand_raw', 'Unknown')
        
        # Platform Info
        system = platform.system()
        release = platform.release()
        
        # Bot Stats
        running_bots = sum(1 for script_key in bot_scripts 
                          if is_bot_running(int(script_key.split('_')[0]), script_key.split('_', 1)[1]))
        
        return {
            'cpu': {
                'percent': cpu_percent,
                'count': cpu_count,
                'brand': cpu_brand[:50]  # Limit length
            },
            'memory': {
                'total': round(memory_total, 2),
                'used': round(memory_used, 2),
                'percent': memory_percent
            },
            'disk': {
                'total': round(disk_total, 2),
                'used': round(disk_used, 2),
                'percent': disk_percent
            },
            'network': {
                'sent_mb': round(bytes_sent, 2),
                'recv_mb': round(bytes_recv, 2)
            },
            'system': {
                'os': f"{system} {release}",
                'python': platform.python_version()
            },
            'bot': {
                'running': running_bots,
                'total_scripts': len(bot_scripts),
                'active_users': len(active_users)
            }
        }
    except Exception as e:
        logger.error(f"System stats error: {e}")
        return None

# ========== HELPER FUNCTIONS ==========
def get_user_folder(user_id):
    user_folder = os.path.join(UPLOAD_BOTS_DIR, str(user_id))
    os.makedirs(user_folder, exist_ok=True)
    return user_folder

def get_user_file_limit(user_id):
    if user_id == OWNER_ID:
        return OWNER_LIMIT
    if user_id in admin_ids:
        return ADMIN_LIMIT
    if user_id in user_subscriptions and user_subscriptions[user_id]['expiry'] > datetime.now():
        return SUBSCRIBED_USER_LIMIT
    return FREE_USER_LIMIT

def get_user_file_count(user_id):
    return len(user_files.get(user_id, []))

def is_bot_running(script_owner_id, file_name):
    script_key = f"{script_owner_id}_{file_name}"
    script_info = bot_scripts.get(script_key)
    if script_info and script_info.get('process'):
        try:
            proc = psutil.Process(script_info['process'].pid)
            is_running = proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE
            if not is_running:
                if 'log_file' in script_info and hasattr(script_info['log_file'], 'close') and not script_info['log_file'].closed:
                    try:
                        script_info['log_file'].close()
                    except Exception as log_e:
                        logger.error(f"Error closing log file during cleanup {script_key}: {log_e}")
                if script_key in bot_scripts:
                    del bot_scripts[script_key]
            return is_running
        except psutil.NoSuchProcess:
            if 'log_file' in script_info and hasattr(script_info['log_file'], 'close') and not script_info['log_file'].closed:
                try:
                    script_info['log_file'].close()
                except Exception as log_e:
                    logger.error(f"Error closing log file during cleanup {script_key}: {log_e}")
            if script_key in bot_scripts:
                del bot_scripts[script_key]
            return False
        except Exception as e:
            logger.error(f"Error checking process status for {script_key}: {e}", exc_info=True)
            return False
    return False

def kill_process_tree(process_info):
    pid = None
    log_file_closed = False
    script_key = process_info.get('script_key', 'N/A')

    try:
        if 'log_file' in process_info and hasattr(process_info['log_file'], 'close') and not process_info['log_file'].closed:
            try:
                process_info['log_file'].close()
                log_file_closed = True
                logger.info(f"Closed log file for {script_key} (PID: {process_info.get('process', {}).get('pid', 'N/A')})")
            except Exception as log_e:
                logger.error(f"Error closing log file during kill for {script_key}: {log_e}")

        process = process_info.get('process')
        if process and hasattr(process, 'pid'):
            pid = process.pid
            if pid:
                try:
                    parent = psutil.Process(pid)
                    children = parent.children(recursive=True)
                    logger.info(f"Killing process tree for {script_key} (PID: {pid}, Children: {[c.pid for c in children]})")

                    for child in children:
                        try:
                            child.terminate()
                        except psutil.NoSuchProcess:
                            pass
                        except Exception as e:
                            logger.error(f"Error terminating child {child.pid} for {script_key}: {e}. Trying kill...")
                            try:
                                child.kill()
                            except Exception:
                                pass

                    gone, alive = psutil.wait_procs(children, timeout=1)
                    for p in alive:
                        try:
                            p.kill()
                        except Exception:
                            pass

                    try:
                        parent.terminate()
                        parent.wait(timeout=1)
                    except (psutil.NoSuchProcess, psutil.TimeoutExpired):
                        try:
                            parent.kill()
                        except Exception:
                            pass
                except psutil.NoSuchProcess:
                    logger.warning(f"Process {pid or 'N/A'} for {script_key} not found.")
        elif log_file_closed:
            logger.warning(f"Process object missing for {script_key}, but log file closed.")
        else:
            logger.error(f"Process object missing for {script_key}, and no log file.")
    except Exception as e:
        logger.error(f"⚠️ Unexpected error killing process tree for PID {pid or 'N/A'} ({script_key}): {e}", exc_info=True)

# ========== AUTO INSTALL & RUN ==========
TELEGRAM_MODULES = {
    'telebot': 'pyTelegramBotAPI',
    'telegram': 'python-telegram-bot',
    'aiogram': 'aiogram',
    'pyrogram': 'pyrogram',
    'telethon': 'telethon',
    'bs4': 'beautifulsoup4',
    'requests': 'requests',
    'pillow': 'Pillow',
    'cv2': 'opencv-python',
    'yaml': 'PyYAML',
    'dotenv': 'python-dotenv',
    'pandas': 'pandas',
    'numpy': 'numpy',
    'flask': 'Flask',
    'psutil': 'psutil',
    'groq': 'groq',
    'pymongo': 'pymongo',
    'asyncio': None,
    'json': None,
    'datetime': None,
    'os': None,
    'sys': None,
    're': None,
    'time': None,
    'threading': None,
    'subprocess': None,
    'zipfile': None,
    'tempfile': None,
    'shutil': None,
    'sqlite3': None,
}

def attempt_install_pip(module_name, message):
    package_name = TELEGRAM_MODULES.get(module_name.lower(), module_name)
    if package_name is None:
        return False
    try:
        bot.reply_to(message, f"🔄 Installing `{package_name}`...", parse_mode='Markdown')
        command = [sys.executable, '-m', 'pip', 'install', package_name]
        result = subprocess.run(command, capture_output=True, text=True, check=False, encoding='utf-8', errors='ignore')
        if result.returncode == 0:
            bot.reply_to(message, f"✅ Installed `{package_name}`.", parse_mode='Markdown')
            return True
        else:
            error_msg = f"❌ Failed to install `{package_name}`.\n```\n{result.stderr or result.stdout}\n```"
            bot.reply_to(message, error_msg, parse_mode='Markdown')
            return False
    except Exception as e:
        bot.reply_to(message, f"❌ Error installing `{package_name}`: {str(e)}")
        return False

def attempt_install_npm(module_name, user_folder, message):
    try:
        bot.reply_to(message, f"📦 Installing Node package `{module_name}`...", parse_mode='Markdown')
        command = ['npm', 'install', module_name]
        result = subprocess.run(command, capture_output=True, text=True, check=False, cwd=user_folder, encoding='utf-8', errors='ignore')
        if result.returncode == 0:
            bot.reply_to(message, f"✅ Installed `{module_name}`.", parse_mode='Markdown')
            return True
        else:
            error_msg = f"❌ Failed to install Node package `{module_name}`.\n```\n{result.stderr or result.stdout}\n```"
            bot.reply_to(message, error_msg, parse_mode='Markdown')
            return False
    except FileNotFoundError:
        bot.reply_to(message, "❌ Error: 'npm' not found.")
        return False
    except Exception as e:
        bot.reply_to(message, f"❌ Error installing Node package `{module_name}`: {str(e)}")
        return False

def run_script(script_path, script_owner_id, user_folder, file_name, message_obj_for_reply, attempt=1):
    max_attempts = 2
    if attempt > max_attempts:
        bot.reply_to(message_obj_for_reply, f"❌ Failed to run '{file_name}' after {max_attempts} attempts.")
        return

    script_key = f"{script_owner_id}_{file_name}"
    logger.info(f"Running Python script: {script_path} (Key: {script_key})")

    try:
        if not os.path.exists(script_path):
            bot.reply_to(message_obj_for_reply, f"❌ Script '{file_name}' not found!")
            if script_owner_id in user_files:
                user_files[script_owner_id] = [f for f in user_files.get(script_owner_id, []) if f[0] != file_name]
            remove_user_file_db(script_owner_id, file_name)
            return

        if attempt == 1:
            check_command = [sys.executable, script_path]
            check_proc = None
            try:
                check_proc = subprocess.Popen(check_command, cwd=user_folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
                stdout, stderr = check_proc.communicate(timeout=5)
                if check_proc.returncode != 0 and stderr:
                    match_py = re.search(r"ModuleNotFoundError: No module named '(.+?)'", stderr)
                    if match_py:
                        module_name = match_py.group(1).strip().strip("'\"")
                        if attempt_install_pip(module_name, message_obj_for_reply):
                            time.sleep(2)
                            threading.Thread(target=run_script, args=(script_path, script_owner_id, user_folder, file_name, message_obj_for_reply, attempt + 1)).start()
                            return
                        else:
                            bot.reply_to(message_obj_for_reply, f"❌ Install failed. Cannot run '{file_name}'.")
                            return
                    else:
                        error_summary = stderr[:500]
                        bot.reply_to(message_obj_for_reply, f"❌ Error in script:\n```\n{error_summary}\n```", parse_mode='Markdown')
                        return
            except subprocess.TimeoutExpired:
                if check_proc and check_proc.poll() is None:
                    check_proc.kill()
                    check_proc.communicate()
            except FileNotFoundError:
                bot.reply_to(message_obj_for_reply, f"❌ Python interpreter not found.")
                return
            finally:
                if check_proc and check_proc.poll() is None:
                    check_proc.kill()
                    check_proc.communicate()

        log_file_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        log_file = None
        try:
            log_file = open(log_file_path, 'w', encoding='utf-8', errors='ignore')
        except Exception as e:
            bot.reply_to(message_obj_for_reply, f"❌ Failed to open log file: {e}")
            return

        startupinfo = None
        if os.name == 'nt':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE

        process = subprocess.Popen(
            [sys.executable, script_path], cwd=user_folder, stdout=log_file, stderr=log_file,
            stdin=subprocess.PIPE, startupinfo=startupinfo, encoding='utf-8', errors='ignore'
        )
        logger.info(f"Started Python process {process.pid} for {script_key}")
        bot_scripts[script_key] = {
            'process': process, 'log_file': log_file, 'file_name': file_name,
            'chat_id': message_obj_for_reply.chat.id,
            'script_owner_id': script_owner_id,
            'start_time': datetime.now(), 'user_folder': user_folder, 'type': 'py', 'script_key': script_key
        }
        bot.reply_to(message_obj_for_reply, f"✅ Python script '{file_name}' started! (PID: {process.pid})")
    except Exception as e:
        error_msg = f"❌ Error running Python script '{file_name}': {str(e)}"
        logger.error(error_msg, exc_info=True)
        bot.reply_to(message_obj_for_reply, error_msg)
        if script_key in bot_scripts:
            kill_process_tree(bot_scripts[script_key])
            del bot_scripts[script_key]

def run_js_script(script_path, script_owner_id, user_folder, file_name, message_obj_for_reply, attempt=1):
    max_attempts = 2
    if attempt > max_attempts:
        bot.reply_to(message_obj_for_reply, f"❌ Failed to run '{file_name}' after {max_attempts} attempts.")
        return

    script_key = f"{script_owner_id}_{file_name}"
    logger.info(f"Running JS script: {script_path} (Key: {script_key})")

    try:
        if not os.path.exists(script_path):
            bot.reply_to(message_obj_for_reply, f"❌ Script '{file_name}' not found!")
            if script_owner_id in user_files:
                user_files[script_owner_id] = [f for f in user_files.get(script_owner_id, []) if f[0] != file_name]
            remove_user_file_db(script_owner_id, file_name)
            return

        if attempt == 1:
            check_command = ['node', script_path]
            check_proc = None
            try:
                check_proc = subprocess.Popen(check_command, cwd=user_folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
                stdout, stderr = check_proc.communicate(timeout=5)
                if check_proc.returncode != 0 and stderr:
                    match_js = re.search(r"Cannot find module '(.+?)'", stderr)
                    if match_js:
                        module_name = match_js.group(1).strip().strip("'\"")
                        if not module_name.startswith('.') and not module_name.startswith('/'):
                            if attempt_install_npm(module_name, user_folder, message_obj_for_reply):
                                time.sleep(2)
                                threading.Thread(target=run_js_script, args=(script_path, script_owner_id, user_folder, file_name, message_obj_for_reply, attempt + 1)).start()
                                return
                            else:
                                bot.reply_to(message_obj_for_reply, f"❌ Install failed. Cannot run '{file_name}'.")
                                return
                    error_summary = stderr[:500]
                    bot.reply_to(message_obj_for_reply, f"❌ Error in script:\n```\n{error_summary}\n```", parse_mode='Markdown')
                    return
            except subprocess.TimeoutExpired:
                if check_proc and check_proc.poll() is None:
                    check_proc.kill()
                    check_proc.communicate()
            except FileNotFoundError:
                bot.reply_to(message_obj_for_reply, "❌ 'node' not found.")
                return
            finally:
                if check_proc and check_proc.poll() is None:
                    check_proc.kill()
                    check_proc.communicate()

        log_file_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        log_file = None
        try:
            log_file = open(log_file_path, 'w', encoding='utf-8', errors='ignore')
        except Exception as e:
            bot.reply_to(message_obj_for_reply, f"❌ Failed to open log file: {e}")
            return

        startupinfo = None
        if os.name == 'nt':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE

        process = subprocess.Popen(
            ['node', script_path], cwd=user_folder, stdout=log_file, stderr=log_file,
            stdin=subprocess.PIPE, startupinfo=startupinfo, encoding='utf-8', errors='ignore'
        )
        logger.info(f"Started JS process {process.pid} for {script_key}")
        bot_scripts[script_key] = {
            'process': process, 'log_file': log_file, 'file_name': file_name,
            'chat_id': message_obj_for_reply.chat.id,
            'script_owner_id': script_owner_id,
            'start_time': datetime.now(), 'user_folder': user_folder, 'type': 'js', 'script_key': script_key
        }
        bot.reply_to(message_obj_for_reply, f"✅ JS script '{file_name}' started! (PID: {process.pid})")
    except Exception as e:
        error_msg = f"❌ Error running JS script '{file_name}': {str(e)}"
        logger.error(error_msg, exc_info=True)
        bot.reply_to(message_obj_for_reply, error_msg)
        if script_key in bot_scripts:
            kill_process_tree(bot_scripts[script_key])
            del bot_scripts[script_key]

# ========== DATABASE OPERATIONS ==========
DB_LOCK = threading.Lock()

def save_user_file(user_id, file_name, file_type='py'):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('INSERT OR REPLACE INTO user_files (user_id, file_name, file_type) VALUES (?, ?, ?)',
                      (user_id, file_name, file_type))
            conn.commit()
            if user_id not in user_files:
                user_files[user_id] = []
            user_files[user_id] = [(fn, ft) for fn, ft in user_files[user_id] if fn != file_name]
            user_files[user_id].append((file_name, file_type))
            logger.info(f"Saved file '{file_name}' for user {user_id}")
        except Exception as e:
            logger.error(f"⚠️ Error saving file: {e}", exc_info=True)
        finally:
            conn.close()

def remove_user_file_db(user_id, file_name):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('DELETE FROM user_files WHERE user_id = ? AND file_name = ?', (user_id, file_name))
            conn.commit()
            if user_id in user_files:
                user_files[user_id] = [f for f in user_files[user_id] if f[0] != file_name]
                if not user_files[user_id]:
                    del user_files[user_id]
            logger.info(f"Removed file '{file_name}' for user {user_id}")
        except Exception as e:
            logger.error(f"⚠️ Error removing file: {e}", exc_info=True)
        finally:
            conn.close()

def add_active_user(user_id):
    active_users.add(user_id)
    # Save to MongoDB
    user_data = {
        'user_id': user_id,
        'first_seen': datetime.now(),
        'last_seen': datetime.now(),
        'updated_at': datetime.now()
    }
    save_user_to_mongo(user_data)
    
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('INSERT OR IGNORE INTO active_users (user_id) VALUES (?)', (user_id,))
            conn.commit()
        except Exception as e:
            logger.error(f"⚠️ Error adding active user: {e}", exc_info=True)
        finally:
            conn.close()

def save_subscription(user_id, expiry):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            expiry_str = expiry.isoformat()
            c.execute('INSERT OR REPLACE INTO subscriptions (user_id, expiry) VALUES (?, ?)', (user_id, expiry_str))
            conn.commit()
            user_subscriptions[user_id] = {'expiry': expiry}
            logger.info(f"Saved subscription for {user_id}, expiry {expiry_str}")
        except Exception as e:
            logger.error(f"⚠️ Error saving subscription: {e}", exc_info=True)
        finally:
            conn.close()

def remove_subscription_db(user_id):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('DELETE FROM subscriptions WHERE user_id = ?', (user_id,))
            conn.commit()
            if user_id in user_subscriptions:
                del user_subscriptions[user_id]
            logger.info(f"Removed subscription for {user_id}")
        except Exception as e:
            logger.error(f"⚠️ Error removing subscription: {e}", exc_info=True)
        finally:
            conn.close()

def add_admin_db(admin_id):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('INSERT OR IGNORE INTO admins (user_id) VALUES (?)', (admin_id,))
            conn.commit()
            admin_ids.add(admin_id)
            logger.info(f"Added admin {admin_id}")
        except Exception as e:
            logger.error(f"⚠️ Error adding admin: {e}", exc_info=True)
        finally:
            conn.close()

def remove_admin_db(admin_id):
    if admin_id == OWNER_ID:
        logger.warning("Attempted to remove OWNER_ID from admins.")
        return False
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        removed = False
        try:
            c.execute('SELECT 1 FROM admins WHERE user_id = ?', (admin_id,))
            if c.fetchone():
                c.execute('DELETE FROM admins WHERE user_id = ?', (admin_id,))
                conn.commit()
                removed = c.rowcount > 0
                if removed:
                    admin_ids.discard(admin_id)
                    logger.info(f"Removed admin {admin_id}")
            else:
                admin_ids.discard(admin_id)
            return removed
        except Exception as e:
            logger.error(f"⚠️ Error removing admin: {e}", exc_info=True)
            return False
        finally:
            conn.close()

# ========== MENU CREATION ==========
def create_main_menu_inline(user_id):
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton('🍁 ᴜᴘᴅᴀᴛᴇꜱ ᴄʜᴀɴɴᴇʟ 🍁', url=UPDATE_CHANNEL),
        types.InlineKeyboardButton('📁 ᴜᴘʟᴏᴀᴅ ꜰɪʟᴇꜱ', callback_data='upload'),
        types.InlineKeyboardButton('📔 ᴄʜᴇᴄᴋ ꜰɪʟᴇꜱ', callback_data='check_files'),
        types.InlineKeyboardButton('⚡ ʙᴏᴛ ꜱᴘᴇᴇᴅ', callback_data='speed'),
        types.InlineKeyboardButton('💻 ᴀɪ ᴀꜱꜱɪꜱᴛᴀɴᴛ', callback_data='ai_assistant'),
        types.InlineKeyboardButton('🔰 ᴄᴏɴᴛᴀᴄᴛ ᴏᴡɴᴇʀ 🔰', url=f'https://t.me/{YOUR_USERNAME.replace("@", "")}')
    ]

    if user_id in admin_ids:
        admin_buttons = [
            types.InlineKeyboardButton('👥 ᴜꜱᴇʀꜱ ʟɪꜱᴛ', callback_data='users_list'),
            types.InlineKeyboardButton('📊 ꜱᴛᴀᴛɪꜱᴛɪᴄꜱ', callback_data='stats'),
            types.InlineKeyboardButton('🎫 ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴꜱ', callback_data='subscription'),
            types.InlineKeyboardButton('🔐 ʟᴏᴄᴋ ʙᴏᴛ' if not bot_locked else '🔓 ᴜɴʟᴏᴄᴋ ʙᴏᴛ',
                                     callback_data='lock_bot' if not bot_locked else 'unlock_bot'),
            types.InlineKeyboardButton('📢 ʙʀᴏᴀᴅᴄᴀꜱᴛ', callback_data='broadcast'),
            types.InlineKeyboardButton('😎 ᴀᴅᴍɪɴ ᴘᴀɴᴇʟ', callback_data='admin_panel'),
            types.InlineKeyboardButton('🚀 ʀᴜɴ ᴀʟʟ ꜱᴄʀɪᴘᴛꜱ', callback_data='run_all_scripts'),
            types.InlineKeyboardButton('🖥️ ꜱʏꜱᴛᴇᴍ ꜱᴛᴀᴛꜱ', callback_data='system_stats')
        ]
        markup.add(buttons[0])
        markup.add(buttons[1], buttons[2])
        markup.add(buttons[3], admin_buttons[0])
        markup.add(admin_buttons[1], admin_buttons[2])
        markup.add(admin_buttons[3], admin_buttons[7])
        markup.add(admin_buttons[4], admin_buttons[6])
        markup.add(admin_buttons[5])
        markup.add(buttons[4], buttons[5])
    else:
        markup.add(buttons[0])
        markup.add(buttons[1], buttons[2])
        markup.add(buttons[3], buttons[4])
        markup.add(types.InlineKeyboardButton('📊 ꜱᴛᴀᴛɪꜱᴛɪᴄꜱ', callback_data='stats'))
        markup.add(buttons[5])
    return markup

def create_reply_keyboard_main_menu(user_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    layout_to_use = ADMIN_COMMAND_BUTTONS_LAYOUT_USER_SPEC if user_id in admin_ids else COMMAND_BUTTONS_LAYOUT_USER_SPEC
    for row_buttons_text in layout_to_use:
        markup.add(*[types.KeyboardButton(text) for text in row_buttons_text])
    return markup

def create_control_buttons(script_owner_id, file_name, is_running=True):
    markup = types.InlineKeyboardMarkup(row_width=2)
    if is_running:
        markup.row(
            types.InlineKeyboardButton("⏹️ ꜱᴛᴏᴘ", callback_data=f'stop_{script_owner_id}_{file_name}'),
            types.InlineKeyboardButton("🔄 ʀᴇꜱᴛᴀʀᴛ", callback_data=f'restart_{script_owner_id}_{file_name}')
        )
        markup.row(
            types.InlineKeyboardButton("🗑️ ᴅᴇʟᴇᴛᴇ", callback_data=f'delete_{script_owner_id}_{file_name}'),
            types.InlineKeyboardButton("📄 ʟᴏɢꜱ", callback_data=f'logs_{script_owner_id}_{file_name}')
        )
    else:
        markup.row(
            types.InlineKeyboardButton("🚀 ꜱᴛᴀʀᴛ", callback_data=f'start_{script_owner_id}_{file_name}'),
            types.InlineKeyboardButton("🗑️ ᴅᴇʟᴇᴛᴇ", callback_data=f'delete_{script_owner_id}_{file_name}')
        )
        markup.row(
            types.InlineKeyboardButton("📄 ᴠɪᴇᴡ ʟᴏɢꜱ", callback_data=f'logs_{script_owner_id}_{file_name}')
        )
    markup.add(types.InlineKeyboardButton("🔙 ʙᴀᴄᴋ ᴛᴏ ꜰɪʟᴇꜱ", callback_data='check_files'))
    return markup

def create_admin_panel():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(
        types.InlineKeyboardButton('➕ ᴀᴅᴅ ᴀᴅᴍɪɴ', callback_data='add_admin'),
        types.InlineKeyboardButton('➖ ʀᴇᴍᴏᴠᴇ ᴀᴅᴍɪɴ', callback_data='remove_admin')
    )
    markup.row(types.InlineKeyboardButton('📋 ʟɪꜱᴛ ᴀᴅᴍɪɴꜱ', callback_data='list_admins'))
    markup.row(types.InlineKeyboardButton('🔙 ʙᴀᴄᴋ ᴛᴏ ᴍᴀɪɴ', callback_data='back_to_main'))
    return markup

def create_subscription_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(
        types.InlineKeyboardButton('➕ ᴀᴅᴅ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ', callback_data='add_subscription'),
        types.InlineKeyboardButton('➖ ʀᴇᴍᴏᴠᴇ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ', callback_data='remove_subscription')
    )
    markup.row(types.InlineKeyboardButton('🔍 ᴄʜᴇᴄᴋ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ', callback_data='check_subscription'))
    markup.row(types.InlineKeyboardButton('🔙 ʙᴀᴄᴋ ᴛᴏ ᴍᴀɪɴ', callback_data='back_to_main'))
    return markup

def create_ai_assistant_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(
        types.InlineKeyboardButton('🤖 ᴀꜱᴋ ᴀɪ', callback_data='ask_ai'),
        types.InlineKeyboardButton('💻 ᴄᴏᴅᴇ ʜᴇʟᴘ', callback_data='code_help')
    )
    markup.row(
        types.InlineKeyboardButton('📚 ʙᴏᴛ ɢᴜɪᴅᴇ', callback_data='bot_guide'),
        types.InlineKeyboardButton('🔧 ᴛʀᴏᴜʙʟᴇꜱʜᴏᴏᴛ', callback_data='troubleshoot')
    )
    markup.row(types.InlineKeyboardButton('🔙 ʙᴀᴄᴋ ᴛᴏ ᴍᴀɪɴ', callback_data='back_to_main'))
    return markup

# ========== FILE HANDLING ==========
def handle_zip_file(downloaded_file_content, file_name_zip, message):
    user_id = message.from_user.id
    user_folder = get_user_folder(user_id)
    temp_dir = None
    try:
        temp_dir = tempfile.mkdtemp(prefix=f"user_{user_id}_zip_")
        zip_path = os.path.join(temp_dir, file_name_zip)
        with open(zip_path, 'wb') as new_file:
            new_file.write(downloaded_file_content)
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            for member in zip_ref.infolist():
                member_path = os.path.abspath(os.path.join(temp_dir, member.filename))
                if not member_path.startswith(os.path.abspath(temp_dir)):
                    raise zipfile.BadZipFile(f"Unsafe path: {member.filename}")
            zip_ref.extractall(temp_dir)

        extracted_items = os.listdir(temp_dir)
        py_files = [f for f in extracted_items if f.endswith('.py')]
        js_files = [f for f in extracted_items if f.endswith('.js')]
        req_file = 'requirements.txt' if 'requirements.txt' in extracted_items else None
        pkg_json = 'package.json' if 'package.json' in extracted_items else None

        if req_file:
            req_path = os.path.join(temp_dir, req_file)
            bot.reply_to(message, f"🔄 Installing Python deps from `{req_file}`...")
            try:
                command = [sys.executable, '-m', 'pip', 'install', '-r', req_path]
                result = subprocess.run(command, capture_output=True, text=True, check=True, encoding='utf-8', errors='ignore')
                bot.reply_to(message, f"✅ Python deps installed.")
            except Exception as e:
                bot.reply_to(message, f"❌ Failed to install Python deps: {e}")
                return

        if pkg_json:
            bot.reply_to(message, f"🔄 Installing Node deps from `{pkg_json}`...")
            try:
                command = ['npm', 'install']
                result = subprocess.run(command, capture_output=True, text=True, check=True, cwd=temp_dir, encoding='utf-8', errors='ignore')
                bot.reply_to(message, f"✅ Node deps installed.")
            except Exception as e:
                bot.reply_to(message, f"❌ Failed to install Node deps: {e}")
                return

        main_script_name = None
        file_type = None
        preferred_py = ['main.py', 'bot.py', 'app.py']
        preferred_js = ['index.js', 'main.js', 'bot.js', 'app.js']
        for p in preferred_py:
            if p in py_files:
                main_script_name = p
                file_type = 'py'
                break
        if not main_script_name:
            for p in preferred_js:
                if p in js_files:
                    main_script_name = p
                    file_type = 'js'
                    break
        if not main_script_name:
            if py_files:
                main_script_name = py_files[0]
                file_type = 'py'
            elif js_files:
                main_script_name = js_files[0]
                file_type = 'js'
        if not main_script_name:
            bot.reply_to(message, "❌ No `.py` or `.js` script found in archive!")
            return

        for item_name in os.listdir(temp_dir):
            src_path = os.path.join(temp_dir, item_name)
            dest_path = os.path.join(user_folder, item_name)
            if os.path.isdir(dest_path):
                shutil.rmtree(dest_path)
            elif os.path.exists(dest_path):
                os.remove(dest_path)
            shutil.move(src_path, dest_path)

        save_user_file(user_id, main_script_name, file_type)
        main_script_path = os.path.join(user_folder, main_script_name)
        bot.reply_to(message, f"✅ Files extracted. Starting main script: `{main_script_name}`...", parse_mode='Markdown')

        if file_type == 'py':
            threading.Thread(target=run_script, args=(main_script_path, user_id, user_folder, main_script_name, message)).start()
        elif file_type == 'js':
            threading.Thread(target=run_js_script, args=(main_script_path, user_id, user_folder, main_script_name, message)).start()

    except zipfile.BadZipFile as e:
        bot.reply_to(message, f"❌ Invalid ZIP file: {e}")
    except Exception as e:
        logger.error(f"⚠️ Error processing zip: {e}", exc_info=True)
        bot.reply_to(message, f"❌ Error processing zip: {str(e)}")
    finally:
        if temp_dir and os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
            except Exception as e:
                logger.error(f"Failed to clean temp dir: {e}")

def handle_js_file(file_path, script_owner_id, user_folder, file_name, message):
    try:
        save_user_file(script_owner_id, file_name, 'js')
        threading.Thread(target=run_js_script, args=(file_path, script_owner_id, user_folder, file_name, message)).start()
    except Exception as e:
        logger.error(f"⚠️ Error processing JS file: {e}", exc_info=True)
        bot.reply_to(message, f"❌ Error processing JS file: {str(e)}")

def handle_py_file(file_path, script_owner_id, user_folder, file_name, message):
    try:
        save_user_file(script_owner_id, file_name, 'py')
        threading.Thread(target=run_script, args=(file_path, script_owner_id, user_folder, file_name, message)).start()
    except Exception as e:
        logger.error(f"⚠️ Error processing Python file: {e}", exc_info=True)
        bot.reply_to(message, f"❌ Error processing Python file: {str(e)}")
        
@bot.message_handler(commands=['install'])
def install_module_cmd(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    now = time.time()

    # Rate limit
    last = install_cooldown.get(user_id, 0)
    if now - last < INSTALL_DELAY:
        bot.reply_to(
            message,
            f"⏳ ᴘʟᴇᴀꜱᴇ ᴡᴀɪᴛ {int(INSTALL_DELAY - (now-last))} ꜱᴇᴄ"
        )
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message, "❗ ᴜꜱᴀɢᴇ:\n/install <module_name>")
        return

    module_name = parts[1].strip()

    # Basic security block
    blocked = ['os', 'sys', 'subprocess', 'shutil']
    if module_name.split()[0] in blocked:
        bot.reply_to(message, "⛔ ᴛʜɪꜱ ᴍᴏᴅᴜʟᴇ ɪꜱ ʙʟᴏᴄᴋᴇᴅ")
        return

    wait = bot.reply_to(
        message,
        f"📦 ɪɴꜱᴛᴀʟʟɪɴɢ <b>{module_name}</b> ...",
        parse_mode='HTML'
    )

    try:
        subprocess.check_output(
            [sys.executable, "-m", "pip", "install", module_name],
            stderr=subprocess.STDOUT,
            timeout=120
        )

        install_cooldown[user_id] = now

        msg = (
            f"✅ <b>ɪɴꜱᴛᴀʟʟ ꜱᴜᴄᴄᴇꜱꜱꜰᴜʟ</b>\n\n"
            f"📦 <code>{module_name}</code>\n"
            f"👤 {message.from_user.first_name}"
        )

        try:
            bot.edit_message_text(msg, chat_id, wait.message_id, parse_mode='HTML')
        except:
            bot.send_message(chat_id, msg, parse_mode='HTML')

    except subprocess.CalledProcessError as e:
        err = e.output.decode(errors='ignore')[:3000]
        bot.send_message(
            chat_id,
            f"❌ <b>ɪɴꜱᴛᴀʟʟ ꜰᴀɪʟᴇᴅ</b>\n\n<code>{err}</code>",
            parse_mode='HTML'
        )
        
@bot.message_handler(commands=['uninstall'])
def uninstall_module_cmd(message):
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message, "❗ ᴜꜱᴀɢᴇ:\n/uninstall <module_name>")
        return

    module_name = parts[1].strip()

    wait = bot.reply_to(message, f"🗑️ ʀᴇᴍᴏᴠɪɴɢ {module_name} ...")

    try:
        subprocess.check_output(
            [sys.executable, "-m", "pip", "uninstall", "-y", module_name],
            stderr=subprocess.STDOUT,
            timeout=120
        )

        bot.edit_message_text(
            f"✅ <b>ᴜɴɪɴꜱᴛᴀʟʟᴇᴅ</b>\n📦 <code>{module_name}</code>",
            message.chat.id,
            wait.message_id,
            parse_mode='HTML'
        )

    except Exception as e:
        bot.send_message(message.chat.id, f"❌ ꜰᴀɪʟᴇᴅ\n{e}")
        
@bot.message_handler(commands=['modules'])
def list_modules_cmd(message):
    try:
        out = subprocess.check_output(
            [sys.executable, "-m", "pip", "list"],
            stderr=subprocess.STDOUT
        ).decode()[:3500]

        bot.send_message(
            message.chat.id,
            f"📦 <b>ɪɴꜱᴛᴀʟʟᴇᴅ ᴍᴏᴅᴜʟᴇꜱ</b>\n\n<code>{out}</code>",
            parse_mode='HTML'
        )
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ {e}")                                                        

# ========== LOGIC FUNCTIONS ==========
def _logic_send_welcome(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    user_name = message.from_user.first_name

    if bot_locked and user_id not in admin_ids:
        bot.send_message(chat_id, "⚠️ ʙᴏᴛ ɪꜱ ʟᴏᴄᴋᴇᴅ. ᴏɴʟʏ ᴀᴅᴍɪɴꜱ.")
        return

    if user_id not in active_users:
        add_active_user(user_id)
        try:
            owner_notification = (f"👤 ɴᴇᴡ ᴜꜱᴇʀ!\n"
                                  f"📛 ɴᴀᴍᴇ: {user_name}\n"
                                  f"👤 ᴜꜱᴇʀɴᴀᴍᴇ: @{message.from_user.username or 'N/A'}\n"
                                  f"🆔 ɪᴅ: `{user_id}`")
            bot.send_message(OWNER_ID, owner_notification, parse_mode='Markdown')
        except Exception as e:
            logger.error(f"Failed to notify owner: {e}")

    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    limit_str = str(file_limit) if file_limit != float('inf') else "ᴜɴʟɪᴍɪᴛᴇᴅ"
    expiry_info = ""
    
    # User status with emojis
    if user_id == OWNER_ID:
        user_status = "👑 ᴏᴡɴᴇʀ"
    elif user_id in admin_ids:
        user_status = "🛡️ ᴀᴅᴍɪɴ"
    elif user_id in user_subscriptions:
        expiry_date = user_subscriptions[user_id].get('expiry')
        if expiry_date and expiry_date > datetime.now():
            user_status = "🌟 ᴘʀᴇᴍɪᴜᴍ"
            days_left = (expiry_date - datetime.now()).days
            expiry_info = f"\n📅 ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ᴇxᴘɪʀᴇꜱ ɪɴ: {days_left} ᴅᴀʏꜱ"
        else:
            user_status = "👤 ꜰʀᴇᴇ ᴜꜱᴇʀ (ᴇxᴘɪʀᴇᴅ)"
            remove_subscription_db(user_id)
    else:
        user_status = "👤 ꜰʀᴇᴇ ᴜꜱᴇʀ"

    # Stylish welcome message
    welcome_msg_text = f"""
╔═══════════════════════╗
   🤖 VISHAL HOSTING BOT 2.0      
╚═══════════════════════╝

✨ Welcome, {user_name}! 

📋 **ᴜꜱᴇʀ ɪɴꜰᴏʀᴍᴀᴛɪᴏɴ:**
├ 🆔 ɪᴅ: `{user_id}`
├ 👤 ᴜꜱᴇʀɴᴀᴍᴇ: `@{message.from_user.username or 'Not set'}`
├ 🎭 ꜱᴛᴀᴛᴜꜱ: {user_status}{expiry_info}
├ 📦 ꜰɪʟᴇꜱ: {current_files} / {limit_str}

🚀 **ꜰᴇᴀᴛᴜʀᴇꜱ:**
├ 🤖 ᴀɪ ᴀꜱꜱɪꜱᴛᴀɴᴛ
├ 📁 ʙᴏᴛ ʜᴏꜱᴛɪɴɢ
├ ⚡ ɪɴꜱᴛᴀɴᴛ ꜱᴇᴛᴜᴘ
├ 🔧 ᴀᴜᴛᴏ ɪɴꜱᴛᴀʟʟ

💡 **ᴛɪᴘꜱ:**
├ 📤 Upload .py, .js or .zip files
├ ⚡ Auto dependency installation
├ 🔄 Manage your running bots
├ ✅ use /install modual to menual 
├ 📊 Check system stats

🔗 **ʟɪɴᴋꜱ:**
├ 📢 Updates: {UPDATE_CHANNEL}
├ 👨💻 Developer: @Its_MeVishall

Use buttons below to navigate! 🎯
"""
    
    main_reply_markup = create_reply_keyboard_main_menu(user_id)
    try:
        bot.send_message(chat_id, welcome_msg_text, reply_markup=main_reply_markup, parse_mode='HTML')
    except Exception as e:
        logger.error(f"Error sending welcome: {e}", exc_info=True)

def _logic_updates_channel(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton('🍁 ᴜᴘᴅᴀᴛᴇꜱ ᴄʜᴀɴɴᴇʟ 🍁', url=UPDATE_CHANNEL))
    bot.reply_to(message, "Click below for updates:", reply_markup=markup)

def _logic_upload_file(message):
    user_id = message.from_user.id
    if bot_locked and user_id not in admin_ids:
        bot.reply_to(message, "⚠️ ʙᴏᴛ ɪꜱ ʟᴏᴄᴋᴇᴅ, ʏᴏᴜ ᴄᴀɴ'ᴛ ᴜᴘʟᴏᴀᴅ ꜰɪʟᴇꜱ.")
        return

    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    if current_files >= file_limit:
        limit_str = str(file_limit) if file_limit != float('inf') else "ᴜɴʟɪᴍɪᴛᴇᴅ"
        bot.reply_to(message, f"⚠️ ꜰɪʟᴇ ʟɪᴍɪᴛ ʀᴇᴀᴄʜᴇᴅ ({current_files}/{limit_str}). ᴅᴇʟᴇᴛᴇ ꜱᴏᴍᴇ ꜰɪʟᴇꜱ ꜰɪʀꜱᴛ.")
        return
    bot.reply_to(message, "📁 ꜱᴇɴᴅ ᴍᴇ ᴀ ᴘʏᴛʜᴏɴ (`.ᴘʏ`), ᴊᴀᴠᴀꜱᴄʀɪᴘᴛ (`.ᴊꜱ`), ᴏʀ ᴢɪᴘ (`.ᴢɪᴘ`) ꜰɪʟᴇ.")

def _logic_check_files(message):
    user_id = message.from_user.id
    user_files_list = user_files.get(user_id, [])
    if not user_files_list:
        bot.reply_to(message, "📊 ʏᴏᴜʀ ꜰɪʟᴇꜱ:\n\n(ɴᴏ ꜰɪʟᴇꜱ ᴜᴘʟᴏᴀᴅᴇᴅ ʏᴇᴛ)")
        return
    markup = types.InlineKeyboardMarkup(row_width=1)
    for file_name, file_type in sorted(user_files_list):
        is_running = is_bot_running(user_id, file_name)
        status_icon = "🟢 ʀᴜɴɴɪɴɢ" if is_running else "🔴 ꜱᴛᴏᴘᴘᴇᴅ"
        btn_text = f"{file_name} ({file_type}) - {status_icon}"
        markup.add(types.InlineKeyboardButton(btn_text, callback_data=f'file_{user_id}_{file_name}'))
    bot.reply_to(message, "📊 ʏᴏᴜʀ ꜰɪʟᴇꜱ:\nᴄʟɪᴄᴋ ᴛᴏ ᴍᴀɴᴀɢᴇ.", reply_markup=markup, parse_mode='Markdown')

def _logic_bot_speed(message):
    user_id = message.from_user.id
    chat_id = message.chat.id

    # Start ping timer
    start_time_ping = time.time()

    # Send initial message
    wait_msg = bot.reply_to(message, "🏓 ᴛᴇꜱᴛɪɴɢ ꜱᴘᴇᴇᴅ...")

    try:
        # Simulate typing
        bot.send_chat_action(chat_id, 'typing')

        # Calculate response time
        response_time = round((time.time() - start_time_ping) * 1000, 2)

        # Calculate uptime safely
        uptime_sec = round(time.time() - start_time_ping, 2)

        # Bot lock status
        status = "🔓 ᴜɴʟᴏᴄᴋᴇᴅ" if not bot_locked else "🔐 ʟᴏᴄᴋᴇᴅ"

        # User level
        if user_id == OWNER_ID:
            user_level = "👑 ᴏᴡɴᴇʀ"
        elif user_id in admin_ids:
            user_level = "🛡️ ᴀᴅᴍɪɴ"
        elif (
            user_id in user_subscriptions
            and user_subscriptions[user_id].get('expiry', datetime.min) > datetime.now()
        ):
            user_level = "🌟 ᴘʀᴇᴍɪᴜᴍ"
        else:
            user_level = "👤 ꜰʀᴇᴇ ᴜꜱᴇʀ"

        # Count running bots safely
        running_bots = sum(
            1 for k in list(bot_scripts.keys())
            if is_bot_running(int(k.split('_')[0]), k.split('_', 1)[1])
        )

        # Build speed message (NO Markdown / NO risky formatting)
        speed_msg = (
            "⚡ ʙᴏᴛ ꜱᴘᴇᴇᴅ & ꜱᴛᴀᴛᴜꜱ\n\n"
            "📊 ᴘᴇʀꜰᴏʀᴍᴀɴᴄᴇ:\n"
            f"• ⏱️ ʀᴇꜱᴘᴏɴꜱᴇ ᴛɪᴍᴇ: {response_time} ms\n"
            f"• 🔧 ꜱᴛᴀᴛᴜꜱ: {status}\n"
            f"• 👤 ʏᴏᴜʀ ʟᴇᴠᴇʟ: {user_level}\n\n"
            "🌐 ꜱʏꜱᴛᴇᴍ:\n"
            f"• 🤖 ʀᴜɴɴɪɴɢ ʙᴏᴛꜱ: {running_bots}\n"
            f"• 👥 ᴀᴄᴛɪᴠᴇ ᴜꜱᴇʀꜱ: {len(active_users)}\n"
            f"• 📦 ᴛᴏᴛᴀʟ ꜰɪʟᴇꜱ: {sum(len(files) for files in user_files.values())}\n\n"
            "🚀 ᴏᴛʜᴇʀ ꜱᴛᴀᴛꜱ:\n"
            f"• 💾 ʏᴏᴜʀ ꜰɪʟᴇꜱ: {len(user_files.get(user_id, []))}\n"
            f"• 🕒 ᴜᴘᴛɪᴍᴇ: {uptime_sec} s"
        )

        # Try editing message, fallback to send
        try:
            bot.edit_message_text(speed_msg, chat_id, wait_msg.message_id)
        except Exception:
            bot.send_message(chat_id, speed_msg)

    except Exception as e:
        logger.error(f"Error during speed test: {e}", exc_info=True)
        try:
            bot.edit_message_text(
                "❌ ꜱᴘᴇᴇᴅ ᴛᴇꜱᴛ ꜰᴀɪʟᴇᴅ. ᴘʟᴇᴀꜱᴇ ᴛʀʏ ᴀɢᴀɪɴ.",
                chat_id,
                wait_msg.message_id
            )
        except Exception:
            bot.send_message(
                chat_id,
                "❌ ꜱᴘᴇᴇᴅ ᴛᴇꜱᴛ ꜰᴀɪʟᴇᴅ. ᴘʟᴇᴀꜱᴇ ᴛʀʏ ᴀɢᴀɪɴ."
            )

def _logic_contact_owner(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton('🔰 ᴄᴏɴᴛᴀᴄᴛ ᴏᴡɴᴇʀ 🔰', url=f'https://t.me/{YOUR_USERNAME.replace("@", "")}'))
    bot.reply_to(message, "Click to contact owner:", reply_markup=markup)

def _logic_subscriptions_panel(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "⚠️ ᴀᴅᴍɪɴ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ʀᴇQᴜɪʀᴇᴅ.")
        return
    bot.reply_to(message, "🎫 ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ᴍᴀɴᴀɢᴇᴍᴇɴᴛ\nꜱᴇʟᴇᴄᴛ ᴀɴ ᴏᴘᴛɪᴏɴ:", reply_markup=create_subscription_menu())

def _logic_statistics(message):
    user_id = message.from_user.id
    total_users = get_total_users_count()
    total_files_records = sum(len(files) for files in user_files.values())

    running_bots_count = 0
    user_running_bots = 0

    for script_key_iter, script_info_iter in list(bot_scripts.items()):
        s_owner_id, _ = script_key_iter.split('_', 1)
        if is_bot_running(int(s_owner_id), script_info_iter['file_name']):
            running_bots_count += 1
            if int(s_owner_id) == user_id:
                user_running_bots += 1

    stats_msg = f"""
📊 ʙᴏᴛ ꜱᴛᴀᴛɪꜱᴛɪᴄꜱ:

👥 **ᴜꜱᴇʀꜱ:**
├ 📈 ᴛᴏᴛᴀʟ ᴜꜱᴇʀꜱ: {total_users}
├ 🎭 ᴀᴄᴛɪᴠᴇ ᴜꜱᴇʀꜱ: {len(active_users)}
├ 👑 ᴀᴅᴍɪɴꜱ: {len(admin_ids)}

🤖 **ʙᴏᴛꜱ:**
├ 📦 ᴛᴏᴛᴀʟ ꜰɪʟᴇꜱ: {total_files_records}
├ 🟢 ʀᴜɴɴɪɴɢ ʙᴏᴛꜱ: {running_bots_count}
├ 🔴 ꜱᴛᴏᴘᴘᴇᴅ: {len(bot_scripts) - running_bots_count}

👤 **ʏᴏᴜʀ ꜱᴛᴀᴛꜱ:**
├ 📁 ʏᴏᴜʀ ꜰɪʟᴇꜱ: {len(user_files.get(user_id, []))}
├ 🚀 ʏᴏᴜʀ ʀᴜɴɴɪɴɢ ʙᴏᴛꜱ: {user_running_bots}
"""

    if user_id in admin_ids:
        stats_msg += f"\n🔧 **ꜱʏꜱᴛᴇᴍ:**\n├ 🔒 ʙᴏᴛ ꜱᴛᴀᴛᴜꜱ: {'🔐 ʟᴏᴄᴋᴇᴅ' if bot_locked else '🔓 ᴜɴʟᴏᴄᴋᴇᴅ'}"

    bot.reply_to(message, stats_msg)

def _logic_broadcast_init(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "⚠️ ᴀᴅᴍɪɴ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ʀᴇQᴜɪʀᴇᴅ.")
        return
    msg = bot.reply_to(message, "📢 ꜱᴇɴᴅ ᴍᴇ ᴛʜᴇ ᴍᴇꜱꜱᴀɢᴇ ʏᴏᴜ ᴡᴀɴᴛ ᴛᴏ ʙʀᴏᴀᴅᴄᴀꜱᴛ ᴛᴏ ᴀʟʟ ᴜꜱᴇʀꜱ.\n/ᴄᴀɴᴄᴇʟ ᴛᴏ ᴄᴀɴᴄᴇʟ.")
    bot.register_next_step_handler(msg, process_broadcast_message)

def _logic_toggle_lock_bot(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "⚠️ ᴀᴅᴍɪɴ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ʀᴇQᴜɪʀᴇᴅ.")
        return
    global bot_locked
    bot_locked = not bot_locked
    status = "ʟᴏᴄᴋᴇᴅ" if bot_locked else "ᴜɴʟᴏᴄᴋᴇᴅ"
    logger.warning(f"Bot {status} by Admin {message.from_user.id}.")
    bot.reply_to(message, f"🔐 ʙᴏᴛ ɪꜱ ɴᴏᴡ {status}.")

def _logic_admin_panel(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "⚠️ ᴀᴅᴍɪɴ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ʀᴇQᴜɪʀᴇᴅ.")
        return
    bot.reply_to(message, "😎 ᴀᴅᴍɪɴ ᴘᴀɴᴇʟ\nꜱᴇʟᴇᴄᴛ ᴀɴ ᴏᴘᴛɪᴏɴ:", reply_markup=create_admin_panel())

def _logic_run_all_scripts(message_or_call):
    if isinstance(message_or_call, telebot.types.Message):
        admin_user_id = message_or_call.from_user.id
        admin_chat_id = message_or_call.chat.id
        reply_func = lambda text, **kwargs: bot.reply_to(message_or_call, text, **kwargs)
        admin_message_obj_for_script_runner = message_or_call
    elif isinstance(message_or_call, telebot.types.CallbackQuery):
        admin_user_id = message_or_call.from_user.id
        admin_chat_id = message_or_call.message.chat.id
        bot.answer_callback_query(message_or_call.id)
        reply_func = lambda text, **kwargs: bot.send_message(admin_chat_id, text, **kwargs)
        admin_message_obj_for_script_runner = message_or_call.message
    else:
        return

    if admin_user_id not in admin_ids:
        reply_func("⚠️ ᴀᴅᴍɪɴ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ʀᴇQᴜɪʀᴇᴅ.")
        return

    reply_func("🔄 ꜱᴛᴀʀᴛɪɴɢ ᴀʟʟ ꜱᴛᴏᴘᴘᴇᴅ ʙᴏᴛꜱ ꜰᴏʀ ᴀʟʟ ᴜꜱᴇʀꜱ...")
    started_count = 0
    attempted_users = 0
    skipped_files = 0

    all_user_files_snapshot = dict(user_files)

    for target_user_id, files_for_user in all_user_files_snapshot.items():
        if not files_for_user:
            continue
        attempted_users += 1
        user_folder = get_user_folder(target_user_id)

        for file_name, file_type in files_for_user:
            if not is_bot_running(target_user_id, file_name):
                file_path = os.path.join(user_folder, file_name)
                if os.path.exists(file_path):
                    try:
                        if file_type == 'py':
                            threading.Thread(target=run_script, args=(file_path, target_user_id, user_folder, file_name, admin_message_obj_for_script_runner)).start()
                            started_count += 1
                        elif file_type == 'js':
                            threading.Thread(target=run_js_script, args=(file_path, target_user_id, user_folder, file_name, admin_message_obj_for_script_runner)).start()
                            started_count += 1
                        time.sleep(0.7)
                    except Exception as e:
                        skipped_files += 1
                else:
                    skipped_files += 1

    summary_msg = (f"✅ ᴀʟʟ ᴜꜱᴇʀꜱ' ʙᴏᴛꜱ ꜱᴛᴀʀᴛᴇᴅ - ꜱᴜᴍᴍᴀʀʏ:\n\n"
                   f"🚀 ꜱᴛᴀʀᴛᴇᴅ: {started_count} ʙᴏᴛꜱ\n"
                   f"👥 ᴜꜱᴇʀꜱ ᴘʀᴏᴄᴇꜱꜱᴇᴅ: {attempted_users}\n")
    if skipped_files > 0:
        summary_msg += f"⚠️ ꜱᴋɪᴘᴘᴇᴅ/ᴇʀʀᴏʀ ꜰɪʟᴇꜱ: {skipped_files}\n"

    reply_func(summary_msg, parse_mode='Markdown')

def _logic_ai_assistant(message):
    bot.reply_to(message, "🤖 ᴀᴛx ᴀɪ ᴀꜱꜱɪꜱᴛᴀɴᴛ\n\nɪ'ᴍ ʜᴇʀᴇ ᴛᴏ ʜᴇʟᴘ ʏᴏᴜ ᴡɪᴛʜ:\n• ᴄᴏᴅɪɴɢ Qᴜᴇꜱᴛɪᴏɴꜱ\n• ʙᴏᴛ ᴅᴇᴠᴇʟᴏᴘᴍᴇɴᴛ\n• ᴛʀᴏᴜʙʟᴇꜱʜᴏᴏᴛɪɴɢ\n• ɢᴇɴᴇʀᴀʟ ɢᴜɪᴅᴀɴᴄᴇ\n\nꜱᴇʟᴇᴄᴛ ᴀɴ ᴏᴘᴛɪᴏɴ ʙᴇʟᴏᴡ ᴏʀ ᴛʏᴘᴇ ʏᴏᴜʀ Qᴜᴇꜱᴛɪᴏɴ:", reply_markup=create_ai_assistant_menu())

def _logic_users_list(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "⚠️ ᴀᴅᴍɪɴ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ʀᴇQᴜɪʀᴇᴅ.")
        return
    
    users = get_all_users_from_mongo()
    if not users:
        bot.reply_to(message, "📭 ɴᴏ ᴜꜱᴇʀꜱ ꜰᴏᴜɴᴅ ɪɴ ᴅᴀᴛᴀʙᴀꜱᴇ.")
        return
    
    total_users = len(users)
    today = datetime.now().date()
    today_users = sum(1 for u in users if 'last_seen' in u and u['last_seen'].date() == today)
    
    # Get recent users (last 7 days)
    recent_users = []
    for user in sorted(users, key=lambda x: x.get('last_seen', datetime.min), reverse=True)[:10]:
        user_id = user.get('user_id', 'N/A')
        last_seen = user.get('last_seen', datetime.min)
        days_ago = (datetime.now() - last_seen).days if last_seen else '?'
        recent_users.append(f"├ 👤 `{user_id}` - {days_ago}ᴅ ᴀɢᴏ")
    
    users_list_msg = f"""
👥 ᴜꜱᴇʀꜱ ʟɪꜱᴛ

📊 **ꜱᴛᴀᴛꜱ:**
├ 📈 ᴛᴏᴛᴀʟ ᴜꜱᴇʀꜱ: {total_users}
├ 🟢 ᴀᴄᴛɪᴠᴇ ᴛᴏᴅᴀʏ: {today_users}
├ 📅 ʟᴀꜱᴛ 7 ᴅᴀʏꜱ: {sum(1 for u in users if 'last_seen' in u and (datetime.now() - u['last_seen']).days <= 7)}

📋 **ʀᴇᴄᴇɴᴛ ᴜꜱᴇʀꜱ:**
{chr(10).join(recent_users[:5])}

💾 **ꜱᴛᴏʀᴀɢᴇ:**
├ 🗃️ ᴍᴏɴɢᴏᴅʙ: {len(users)} ʀᴇᴄᴏʀᴅꜱ
├ 📁 ꜱQʟɪᴛᴇ: {len(active_users)} ᴀᴄᴛɪᴠᴇ

ᴜꜱᴇ /ꜱᴛᴀᴛꜱ ꜰᴏʀ ᴍᴏʀᴇ ᴅᴇᴛᴀɪʟᴇᴅ ꜱᴛᴀᴛɪꜱᴛɪᴄꜱ.
"""
    
    if total_users > 5:
        users_list_msg += f"\n📄 ꜱʜᴏᴡɪɴɢ 5/10 ʀᴇᴄᴇɴᴛ ᴜꜱᴇʀꜱ. ᴜꜱᴇ /ᴇxᴘᴏʀᴛ ᴛᴏ ɢᴇᴛ ꜰᴜʟʟ ʟɪꜱᴛ."
    
    bot.reply_to(message, users_list_msg, parse_mode='Markdown')

def _logic_system_stats(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "⚠️ ᴀᴅᴍɪɴ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ʀᴇQᴜɪʀᴇᴅ.")
        return
    
    stats = get_system_stats()
    if not stats:
        bot.reply_to(message, "❌ ꜰᴀɪʟᴇᴅ ᴛᴏ ɢᴇᴛ ꜱʏꜱᴛᴇᴍ ꜱᴛᴀᴛꜱ.")
        return
    
    system_msg = f"""
🖥️ ꜱʏꜱᴛᴇᴍ ꜱᴛᴀᴛᴜꜱ

💻 **ᴄᴘᴜ:**
├ 🏷️ ʙʀᴀɴᴅ: {stats['cpu']['brand']}
├ 🎛️ ᴄᴏʀᴇꜱ: {stats['cpu']['count']}
├ 📊 ᴜꜱᴀɢᴇ: {stats['cpu']['percent']}%

💾 **ᴍᴇᴍᴏʀʏ:**
├ 📦 ᴛᴏᴛᴀʟ: {stats['memory']['total']}ɢʙ
├ 📈 ᴜꜱᴇᴅ: {stats['memory']['used']}ɢʙ
├ 📊 ᴘᴇʀᴄᴇɴᴛ: {stats['memory']['percent']}%

💿 **ᴅɪꜱᴋ:**
├ 📦 ᴛᴏᴛᴀʟ: {stats['disk']['total']}ɢʙ
├ 📈 ᴜꜱᴇᴅ: {stats['disk']['used']}ɢʙ
├ 📊 ᴘᴇʀᴄᴇɴᴛ: {stats['disk']['percent']}%

🌐 **ɴᴇᴛᴡᴏʀᴋ:**
├ 📤 ꜱᴇɴᴛ: {stats['network']['sent_mb']}ᴍʙ
├ 📥 ʀᴇᴄᴠ: {stats['network']['recv_mb']}ᴍʙ

🤖 **ʙᴏᴛ ꜱᴛᴀᴛꜱ:**
├ 🟢 ʀᴜɴɴɪɴɢ: {stats['bot']['running']}
├ 📦 ᴛᴏᴛᴀʟ ꜱᴄʀɪᴘᴛꜱ: {stats['bot']['total_scripts']}
├ 👥 ᴀᴄᴛɪᴠᴇ ᴜꜱᴇʀꜱ: {stats['bot']['active_users']}

⚙️ **ꜱʏꜱᴛᴇᴍ:**
├ 🖥️ ᴏꜱ: {stats['system']['os']}
├ 🐍 ᴘʏᴛʜᴏɴ: {stats['system']['python']}
"""
    
    bot.reply_to(message, system_msg)

# ========== COMMAND HANDLERS ==========
@bot.message_handler(commands=['start', 'help'])
def command_send_welcome(message):
    _logic_send_welcome(message)

@bot.message_handler(commands=['status', 'stats'])
def command_show_status(message):
    _logic_statistics(message)

@bot.message_handler(commands=['dev', 'ai', 'assistant'])
def command_ai_assistant(message):
    _logic_ai_assistant(message)

@bot.message_handler(commands=['users'])
def command_users_list(message):
    _logic_users_list(message)

@bot.message_handler(commands=['system', 'cpu'])
def command_system_stats(message):
    _logic_system_stats(message)

BUTTON_TEXT_TO_LOGIC = {
    "🍁 ᴜᴘᴅᴀᴛᴇꜱ ᴄʜᴀɴɴᴇʟ 🍁": _logic_updates_channel,
    "📁 ᴜᴘʟᴏᴀᴅ ꜰɪʟᴇꜱ": _logic_upload_file,
    "📔 ᴄʜᴇᴄᴋ ꜰɪʟᴇꜱ": _logic_check_files,
    "⚡ ʙᴏᴛ ꜱᴘᴇᴇᴅ": _logic_bot_speed,
    "🔰 ᴄᴏɴᴛᴀᴄᴛ ᴏᴡɴᴇʀ 🔰": _logic_contact_owner,
    "📊 ꜱᴛᴀᴛɪꜱᴛɪᴄꜱ": _logic_statistics,
    "💻 ᴀɪ ᴀꜱꜱɪꜱᴛᴀɴᴛ": _logic_ai_assistant,
    "👥 ᴜꜱᴇʀꜱ ʟɪꜱᴛ": _logic_users_list,
    "🎫 ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴꜱ": _logic_subscriptions_panel,
    "📢 ʙʀᴏᴀᴅᴄᴀꜱᴛ": _logic_broadcast_init,
    "🔐 ʟᴏᴄᴋ ʙᴏᴛ": _logic_toggle_lock_bot,
    "🚀 ʀᴜɴ ᴀʟʟ ꜱᴄʀɪᴘᴛꜱ": _logic_run_all_scripts,
    "😎 ᴀᴅᴍɪɴ ᴘᴀɴᴇʟ": _logic_admin_panel,
    "🖥️ ꜱʏꜱᴛᴇᴍ ꜱᴛᴀᴛꜱ": _logic_system_stats,
}

@bot.message_handler(func=lambda message: message.text in BUTTON_TEXT_TO_LOGIC)
def handle_button_text(message):
    logic_func = BUTTON_TEXT_TO_LOGIC.get(message.text)
    if logic_func:
        logic_func(message)

@bot.message_handler(commands=['updateschannel', 'uploadfile', 'checkfiles', 'botspeed', 'contactowner',
                               'subscriptions', 'statistics', 'broadcast', 'lockbot', 'adminpanel', 
                               'runningallcode', 'ai', 'users', 'system'])
def handle_commands(message):
    cmd = message.text[1:].lower()
    
    command_map = {
        'updateschannel': _logic_updates_channel,
        'uploadfile': _logic_upload_file,
        'checkfiles': _logic_check_files,
        'botspeed': _logic_bot_speed,
        'contactowner': _logic_contact_owner,
        'subscriptions': _logic_subscriptions_panel,
        'statistics': _logic_statistics,
        'broadcast': _logic_broadcast_init,
        'lockbot': _logic_toggle_lock_bot,
        'adminpanel': _logic_admin_panel,
        'runningallcode': _logic_run_all_scripts,
        'ai': _logic_ai_assistant,
        'assistant': _logic_ai_assistant,
        'dev': _logic_ai_assistant,
        'users': _logic_users_list,
        'system': _logic_system_stats,
        'cpu': _logic_system_stats,
    }
    
    if cmd in command_map:
        command_map[cmd](message)

@bot.message_handler(commands=['ping'])
def ping(message):
    start_ping_time = time.time()
    msg = bot.reply_to(message, "🏓 ᴘɪɴɢ!")
    latency = round((time.time() - start_ping_time) * 1000, 2)
    bot.edit_message_text(f"🏓 ᴘᴏɴɢ! ʟᴀᴛᴇɴᴄʏ: {latency} ᴍꜱ", message.chat.id, msg.message_id)

# ========== AI CHAT HANDLER ==========
@bot.message_handler(func=lambda message: True, content_types=['text'])
def handle_text_message(message):
    user_id = message.from_user.id
    
    # Check if it's a command (starts with /)
    if message.text.startswith('/'):
        return
    
    # Check if user is asking AI (context based)
    ai_keywords = ['how to', 'help with', 'explain', 'what is', 'why', 'code', 'bot', 'python', 'javascript', 'telegram']
    user_text = message.text.lower()
    
    if any(keyword in user_text for keyword in ai_keywords):
        # Show typing action
        bot.send_chat_action(message.chat.id, 'typing')
        
        # Ask AI
        reply_msg = bot.reply_to(message, "🤖 ᴛʜɪɴᴋɪɴɢ...")
        ai_response = ask_groq_ai(message.text, f"User ID: {user_id}")
        
        # Format response
        formatted_response = f"""
🤖 **ᴀᴛx ᴀɪ ʀᴇꜱᴘᴏɴꜱᴇ:**

{ai_response}

📝 *ᴛɪᴘ:* ꜰᴏʀ ᴍᴏʀᴇ ꜱᴘᴇᴄɪꜰɪᴄ ʜᴇʟᴘ, ᴜꜱᴇ /ᴅᴇᴠ ᴄᴏᴍᴍᴀɴᴅ.
        """
        
        bot.edit_message_text(formatted_response, message.chat.id, reply_msg.message_id, parse_mode='Markdown')
        return
    
    # Default response for non-ai messages
    bot.reply_to(message, "💡 ᴜꜱᴇ ᴛʜᴇ ʙᴜᴛᴛᴏɴꜱ ʙᴇʟᴏᴡ ᴛᴏ ɴᴀᴠɪɢᴀᴛᴇ ᴏʀ ᴛʏᴘᴇ /ʜᴇʟᴘ ꜰᴏʀ ᴀꜱꜱɪꜱᴛᴀɴᴄᴇ.")

# ========== DOCUMENT HANDLER ==========
@bot.message_handler(content_types=['document'])
def handle_file_upload_doc(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    doc = message.document

    if bot_locked and user_id not in admin_ids:
        bot.reply_to(message, "⚠️ ʙᴏᴛ ɪꜱ ʟᴏᴄᴋᴇᴅ, ʏᴏᴜ ᴄᴀɴ'ᴛ ᴜᴘʟᴏᴀᴅ ꜰɪʟᴇꜱ.")
        return

    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    if current_files >= file_limit:
        limit_str = str(file_limit) if file_limit != float('inf') else "ᴜɴʟɪᴍɪᴛᴇᴅ"
        bot.reply_to(message, f"⚠️ ꜰɪʟᴇ ʟɪᴍɪᴛ ʀᴇᴀᴄʜᴇᴅ ({current_files}/{limit_str}).")
        return

    file_name = doc.file_name
    if not file_name:
        bot.reply_to(message, "⚠️ ɴᴏ ꜰɪʟᴇ ɴᴀᴍᴇ.")
        return
    file_ext = os.path.splitext(file_name)[1].lower()
    if file_ext not in ['.py', '.js', '.zip']:
        bot.reply_to(message, "⚠️ ɪɴᴠᴀʟɪᴅ ꜰɪʟᴇ ᴛʏᴘᴇ! ᴏɴʟʏ `.ᴘʏ`, `.ᴊꜱ`, `.ᴢɪᴘ` ᴀʀᴇ ᴀʟʟᴏᴡᴇᴅ.")
        return
    max_file_size = 20 * 1024 * 1024
    if doc.file_size > max_file_size:
        bot.reply_to(message, f"⚠️ ꜰɪʟᴇ ɪꜱ ᴛᴏᴏ ʟᴀʀɢᴇ (ᴍᴀx: {max_file_size // 1024 // 1024} ᴍʙ).")
        return

    try:
        try:
            bot.forward_message(OWNER_ID, chat_id, message.message_id)
            bot.send_message(OWNER_ID, f"📤 ꜰɪʟᴇ '{file_name}' ᴜᴘʟᴏᴀᴅᴇᴅ ʙʏ {message.from_user.first_name} (`{user_id}`)", parse_mode='Markdown')
        except Exception as e:
            logger.error(f"Failed to forward to owner: {e}")

        download_wait_msg = bot.reply_to(message, f"📥 ᴅᴏᴡɴʟᴏᴀᴅɪɴɢ `{file_name}`...")
        file_info_tg_doc = bot.get_file(doc.file_id)
        downloaded_file_content = bot.download_file(file_info_tg_doc.file_path)
        bot.edit_message_text(f"✅ ᴅᴏᴡɴʟᴏᴀᴅᴇᴅ `{file_name}`. ᴘʀᴏᴄᴇꜱꜱɪɴɢ...", chat_id, download_wait_msg.message_id)
        user_folder = get_user_folder(user_id)

        if file_ext == '.zip':
            handle_zip_file(downloaded_file_content, file_name, message)
        else:
            file_path = os.path.join(user_folder, file_name)
            with open(file_path, 'wb') as f:
                f.write(downloaded_file_content)
            if file_ext == '.js':
                handle_js_file(file_path, user_id, user_folder, file_name, message)
            elif file_ext == '.py':
                handle_py_file(file_path, user_id, user_folder, file_name, message)
    except Exception as e:
        logger.error(f"⚠️ Error handling file: {e}", exc_info=True)
        bot.reply_to(message, f"❌ ᴇʀʀᴏʀ: {str(e)}")

# ========== CALLBACK QUERY HANDLERS ==========
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    user_id = call.from_user.id
    data = call.data

    if bot_locked and user_id not in admin_ids and data not in ['back_to_main', 'speed', 'stats', 'ai_assistant']:
        bot.answer_callback_query(call.id, "⚠️ ʙᴏᴛ ɪꜱ ʟᴏᴄᴋᴇᴅ. ᴏɴʟʏ ᴀᴅᴍɪɴꜱ.", show_alert=True)
        return

    try:
        if data == 'upload':
            upload_callback(call)
        elif data == 'check_files':
            check_files_callback(call)
        elif data.startswith('file_'):
            file_control_callback(call)
        elif data.startswith('start_'):
            start_bot_callback(call)
        elif data.startswith('stop_'):
            stop_bot_callback(call)
        elif data.startswith('restart_'):
            restart_bot_callback(call)
        elif data.startswith('delete_'):
            delete_bot_callback(call)
        elif data.startswith('logs_'):
            logs_bot_callback(call)
        elif data == 'speed':
            speed_callback(call)
        elif data == 'back_to_main':
            back_to_main_callback(call)
        elif data == 'ai_assistant':
            ai_assistant_callback(call)
        elif data == 'ask_ai':
            ask_ai_callback(call)
        elif data == 'code_help':
            code_help_callback(call)
        elif data == 'bot_guide':
            bot_guide_callback(call)
        elif data == 'troubleshoot':
            troubleshoot_callback(call)
        elif data == 'users_list':
            users_list_callback(call)
        elif data == 'system_stats':
            system_stats_callback(call)
        elif data.startswith('confirm_broadcast_'):
            handle_confirm_broadcast(call)
        elif data == 'cancel_broadcast':
            handle_cancel_broadcast(call)
        elif data == 'subscription':
            admin_required_callback(call, subscription_management_callback)
        elif data == 'stats':
            stats_callback(call)
        elif data == 'lock_bot':
            admin_required_callback(call, lock_bot_callback)
        elif data == 'unlock_bot':
            admin_required_callback(call, unlock_bot_callback)
        elif data == 'run_all_scripts':
            admin_required_callback(call, run_all_scripts_callback)
        elif data == 'broadcast':
            admin_required_callback(call, broadcast_init_callback)
        elif data == 'admin_panel':
            admin_required_callback(call, admin_panel_callback)
        elif data == 'add_admin':
            owner_required_callback(call, add_admin_init_callback)
        elif data == 'remove_admin':
            owner_required_callback(call, remove_admin_init_callback)
        elif data == 'list_admins':
            admin_required_callback(call, list_admins_callback)
        elif data == 'add_subscription':
            admin_required_callback(call, add_subscription_init_callback)
        elif data == 'remove_subscription':
            admin_required_callback(call, remove_subscription_init_callback)
        elif data == 'check_subscription':
            admin_required_callback(call, check_subscription_init_callback)
        else:
            bot.answer_callback_query(call.id, "ɪɴᴠᴀʟɪᴅ ᴀᴄᴛɪᴏɴ.")
    except Exception as e:
        logger.error(f"Error handling callback '{data}': {e}", exc_info=True)
        try:
            bot.answer_callback_query(call.id, "ᴀɴ ᴇʀʀᴏʀ ᴏᴄᴄᴜʀʀᴇᴅ.", show_alert=True)
        except Exception:
            pass

def admin_required_callback(call, func_to_run):
    if call.from_user.id not in admin_ids:
        bot.answer_callback_query(call.id, "⚠️ ᴀᴅᴍɪɴ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ʀᴇQᴜɪʀᴇᴅ.", show_alert=True)
        return
    func_to_run(call)

def owner_required_callback(call, func_to_run):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "⚠️ ᴏᴡɴᴇʀ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ʀᴇQᴜɪʀᴇᴅ.", show_alert=True)
        return
    func_to_run(call)

def upload_callback(call):
    user_id = call.from_user.id
    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    if current_files >= file_limit:
        limit_str = str(file_limit) if file_limit != float('inf') else "ᴜɴʟɪᴍɪᴛᴇᴅ"
        bot.answer_callback_query(call.id, f"⚠️ ꜰɪʟᴇ ʟɪᴍɪᴛ ʀᴇᴀᴄʜᴇᴅ ({current_files}/{limit_str}).", show_alert=True)
        return
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "📁 ꜱᴇɴᴅ ᴍᴇ ᴀ ᴘʏᴛʜᴏɴ (`.ᴘʏ`), ᴊᴀᴠᴀꜱᴄʀɪᴘᴛ (`.ᴊꜱ`), ᴏʀ ᴢɪᴘ (`.ᴢɪᴘ`) ꜰɪʟᴇ.")

def check_files_callback(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    user_files_list = user_files.get(user_id, [])
    if not user_files_list:
        bot.answer_callback_query(call.id, "⚠️ ɴᴏ ꜰɪʟᴇꜱ ᴜᴘʟᴏᴀᴅᴇᴅ ʏᴇᴛ.", show_alert=True)
        try:
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🔙 ʙᴀᴄᴋ ᴛᴏ ᴍᴀɪɴ", callback_data='back_to_main'))
            bot.edit_message_text("📊 ʏᴏᴜʀ ꜰɪʟᴇꜱ:\n\n(ɴᴏ ꜰɪʟᴇꜱ ᴜᴘʟᴏᴀᴅᴇᴅ ʏᴇᴛ)", chat_id, call.message.message_id, reply_markup=markup)
        except Exception as e:
            logger.error(f"Error editing msg: {e}")
        return
    bot.answer_callback_query(call.id)
    markup = types.InlineKeyboardMarkup(row_width=1)
    for file_name, file_type in sorted(user_files_list):
        is_running = is_bot_running(user_id, file_name)
        status_icon = "🟢 ʀᴜɴɴɪɴɢ" if is_running else "🔴 ꜱᴛᴏᴘᴘᴇᴅ"
        btn_text = f"{file_name} ({file_type}) - {status_icon}"
        markup.add(types.InlineKeyboardButton(btn_text, callback_data=f'file_{user_id}_{file_name}'))
    markup.add(types.InlineKeyboardButton("🔙 ʙᴀᴄᴋ ᴛᴏ ᴍᴀɪɴ", callback_data='back_to_main'))
    try:
        bot.edit_message_text("📊 ʏᴏᴜʀ ꜰɪʟᴇꜱ:\nᴄʟɪᴄᴋ ᴛᴏ ᴍᴀɴᴀɢᴇ.", chat_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error editing msg: {e}")

def file_control_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id

        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "⚠️ ʏᴏᴜ ᴄᴀɴ'ᴛ ᴍᴀɴᴀɢᴇ ᴏᴛʜᴇʀꜱ' ꜰɪʟᴇꜱ.", show_alert=True)
            check_files_callback(call)
            return

        user_files_list = user_files.get(script_owner_id, [])
        if not any(f[0] == file_name for f in user_files_list):
            bot.answer_callback_query(call.id, "⚠️ ꜰɪʟᴇ ɴᴏᴛ ꜰᴏᴜɴᴅ.", show_alert=True)
            check_files_callback(call)
            return

        bot.answer_callback_query(call.id)
        is_running = is_bot_running(script_owner_id, file_name)
        status_text = '🟢 ʀᴜɴɴɪɴɢ' if is_running else '🔴 ꜱᴛᴏᴘᴘᴇᴅ'
        file_type = next((f[1] for f in user_files_list if f[0] == file_name), '?')
        try:
            bot.edit_message_text(
                f"🔧 ᴍᴀɴᴀɢᴇ ꜰɪʟᴇ: `{file_name}` ({file_type}) ꜰᴏʀ ᴜꜱᴇʀ `{script_owner_id}`\nꜱᴛᴀᴛᴜꜱ: {status_text}",
                call.message.chat.id, call.message.message_id,
                reply_markup=create_control_buttons(script_owner_id, file_name, is_running),
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error editing msg: {e}")
    except Exception as e:
        logger.error(f"Error in file_control_callback: {e}", exc_info=True)
        bot.answer_callback_query(call.id, "ᴇʀʀᴏʀ.", show_alert=True)

def start_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "⚠️ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ᴅᴇɴɪᴇᴅ.", show_alert=True)
            return

        user_files_list = user_files.get(script_owner_id, [])
        file_info = next((f for f in user_files_list if f[0] == file_name), None)
        if not file_info:
            bot.answer_callback_query(call.id, "⚠️ ꜰɪʟᴇ ɴᴏᴛ ꜰᴏᴜɴᴅ.", show_alert=True)
            check_files_callback(call)
            return

        file_type = file_info[1]
        user_folder = get_user_folder(script_owner_id)
        file_path = os.path.join(user_folder, file_name)

        if not os.path.exists(file_path):
            bot.answer_callback_query(call.id, f"⚠️ ꜰɪʟᴇ `{file_name}` ᴍɪꜱꜱɪɴɢ!", show_alert=True)
            remove_user_file_db(script_owner_id, file_name)
            check_files_callback(call)
            return

        if is_bot_running(script_owner_id, file_name):
            bot.answer_callback_query(call.id, f"⚠️ `{file_name}` ɪꜱ ᴀʟʀᴇᴀᴅʏ ʀᴜɴɴɪɴɢ.", show_alert=True)
            try:
                bot.edit_message_reply_markup(chat_id_for_reply, call.message.message_id, reply_markup=create_control_buttons(script_owner_id, file_name, True))
            except Exception as e:
                logger.error(f"Error updating buttons: {e}")
            return

        bot.answer_callback_query(call.id, f"🚀 ꜱᴛᴀʀᴛɪɴɢ {file_name}...")

        if file_type == 'py':
            threading.Thread(target=run_script, args=(file_path, script_owner_id, user_folder, file_name, call.message)).start()
        elif file_type == 'js':
            threading.Thread(target=run_js_script, args=(file_path, script_owner_id, user_folder, file_name, call.message)).start()

        time.sleep(1.5)
        is_now_running = is_bot_running(script_owner_id, file_name)
        status_text = '🟢 ʀᴜɴɴɪɴɢ' if is_now_running else '🟡 ꜱᴛᴀʀᴛɪɴɢ'
        try:
            bot.edit_message_text(
                f"🔧 ᴍᴀɴᴀɢᴇ ꜰɪʟᴇ: `{file_name}` ({file_type}) ꜰᴏʀ ᴜꜱᴇʀ `{script_owner_id}`\nꜱᴛᴀᴛᴜꜱ: {status_text}",
                chat_id_for_reply, call.message.message_id,
                reply_markup=create_control_buttons(script_owner_id, file_name, is_now_running), parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error editing msg: {e}")
    except Exception as e:
        logger.error(f"Error in start_bot_callback: {e}", exc_info=True)
        bot.answer_callback_query(call.id, "ᴇʀʀᴏʀ ꜱᴛᴀʀᴛɪɴɢ ꜱᴄʀɪᴘᴛ.", show_alert=True)

def stop_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "⚠️ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ᴅᴇɴɪᴇᴅ.", show_alert=True)
            return

        user_files_list = user_files.get(script_owner_id, [])
        if not any(f[0] == file_name for f in user_files_list):
            bot.answer_callback_query(call.id, "⚠️ ꜰɪʟᴇ ɴᴏᴛ ꜰᴏᴜɴᴅ.", show_alert=True)
            check_files_callback(call)
            return

        script_key = f"{script_owner_id}_{file_name}"

        if not is_bot_running(script_owner_id, file_name):
            bot.answer_callback_query(call.id, f"⚠️ `{file_name}` ɪꜱ ᴀʟʀᴇᴀᴅʏ ꜱᴛᴏᴘᴘᴇᴅ.", show_alert=True)
            try:
                bot.edit_message_text(
                    f"🔧 ᴍᴀɴᴀɢᴇ ꜰɪʟᴇ: `{file_name}` ꜰᴏʀ ᴜꜱᴇʀ `{script_owner_id}`\nꜱᴛᴀᴛᴜꜱ: 🔴 ꜱᴛᴏᴘᴘᴇᴅ",
                    chat_id_for_reply, call.message.message_id,
                    reply_markup=create_control_buttons(script_owner_id, file_name, False), parse_mode='Markdown')
            except Exception as e:
                logger.error(f"Error updating buttons: {e}")
            return

        bot.answer_callback_query(call.id, f"⏹️ ꜱᴛᴏᴘᴘɪɴɢ {file_name}...")
        process_info = bot_scripts.get(script_key)
        if process_info:
            kill_process_tree(process_info)
            if script_key in bot_scripts:
                del bot_scripts[script_key]

        try:
            bot.edit_message_text(
                f"🔧 ᴍᴀɴᴀɢᴇ ꜰɪʟᴇ: `{file_name}` ꜰᴏʀ ᴜꜱᴇʀ `{script_owner_id}`\nꜱᴛᴀᴛᴜꜱ: 🔴 ꜱᴛᴏᴘᴘᴇᴅ",
                chat_id_for_reply, call.message.message_id,
                reply_markup=create_control_buttons(script_owner_id, file_name, False), parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error editing msg: {e}")
    except Exception as e:
        logger.error(f"Error in stop_bot_callback: {e}", exc_info=True)
        bot.answer_callback_query(call.id, "ᴇʀʀᴏʀ ꜱᴛᴏᴘᴘɪɴɢ ꜱᴄʀɪᴘᴛ.", show_alert=True)

def restart_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "⚠️ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ᴅᴇɴɪᴇᴅ.", show_alert=True)
            return

        user_files_list = user_files.get(script_owner_id, [])
        file_info = next((f for f in user_files_list if f[0] == file_name), None)
        if not file_info:
            bot.answer_callback_query(call.id, "⚠️ ꜰɪʟᴇ ɴᴏᴛ ꜰᴏᴜɴᴅ.", show_alert=True)
            check_files_callback(call)
            return

        file_type = file_info[1]
        user_folder = get_user_folder(script_owner_id)
        file_path = os.path.join(user_folder, file_name)
        script_key = f"{script_owner_id}_{file_name}"

        if not os.path.exists(file_path):
            bot.answer_callback_query(call.id, f"⚠️ ꜰɪʟᴇ `{file_name}` ᴍɪꜱꜱɪɴɢ!", show_alert=True)
            remove_user_file_db(script_owner_id, file_name)
            if script_key in bot_scripts:
                del bot_scripts[script_key]
            check_files_callback(call)
            return

        bot.answer_callback_query(call.id, f"🔄 ʀᴇꜱᴛᴀʀᴛɪɴɢ {file_name}...")
        if is_bot_running(script_owner_id, file_name):
            process_info = bot_scripts.get(script_key)
            if process_info:
                kill_process_tree(process_info)
            if script_key in bot_scripts:
                del bot_scripts[script_key]
            time.sleep(1.5)

        if file_type == 'py':
            threading.Thread(target=run_script, args=(file_path, script_owner_id, user_folder, file_name, call.message)).start()
        elif file_type == 'js':
            threading.Thread(target=run_js_script, args=(file_path, script_owner_id, user_folder, file_name, call.message)).start()

        time.sleep(1.5)
        is_now_running = is_bot_running(script_owner_id, file_name)
        status_text = '🟢 ʀᴜɴɴɪɴɢ' if is_now_running else '🟡 ʀᴇꜱᴛᴀʀᴛɪɴɢ'
        try:
            bot.edit_message_text(
                f"🔧 ᴍᴀɴᴀɢᴇ ꜰɪʟᴇ: `{file_name}` ({file_type}) ꜰᴏʀ ᴜꜱᴇʀ `{script_owner_id}`\nꜱᴛᴀᴛᴜꜱ: {status_text}",
                chat_id_for_reply, call.message.message_id,
                reply_markup=create_control_buttons(script_owner_id, file_name, is_now_running), parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error editing msg: {e}")
    except Exception as e:
        logger.error(f"Error in restart_bot_callback: {e}", exc_info=True)
        bot.answer_callback_query(call.id, "ᴇʀʀᴏʀ ʀᴇꜱᴛᴀʀᴛɪɴɢ.", show_alert=True)

def delete_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "⚠️ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ᴅᴇɴɪᴇᴅ.", show_alert=True)
            return

        user_files_list = user_files.get(script_owner_id, [])
        if not any(f[0] == file_name for f in user_files_list):
            bot.answer_callback_query(call.id, "⚠️ ꜰɪʟᴇ ɴᴏᴛ ꜰᴏᴜɴᴅ.", show_alert=True)
            check_files_callback(call)
            return

        bot.answer_callback_query(call.id, f"🗑️ ᴅᴇʟᴇᴛɪɴɢ {file_name}...")
        script_key = f"{script_owner_id}_{file_name}"
        if is_bot_running(script_owner_id, file_name):
            process_info = bot_scripts.get(script_key)
            if process_info:
                kill_process_tree(process_info)
            if script_key in bot_scripts:
                del bot_scripts[script_key]
            time.sleep(0.5)

        user_folder = get_user_folder(script_owner_id)
        file_path = os.path.join(user_folder, file_name)
        log_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
        if os.path.exists(log_path):
            try:
                os.remove(log_path)
            except Exception:
                pass

        remove_user_file_db(script_owner_id, file_name)
        try:
            bot.edit_message_text(
                f"🗑️ ᴅᴇʟᴇᴛᴇᴅ `{file_name}` (ꜰʀᴏᴍ ᴜꜱᴇʀ `{script_owner_id}`)!",
                chat_id_for_reply, call.message.message_id, reply_markup=None, parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error editing msg: {e}")
            bot.send_message(chat_id_for_reply, f"🗑️ ᴅᴇʟᴇᴛᴇᴅ `{file_name}`.", parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error in delete_bot_callback: {e}", exc_info=True)
        bot.answer_callback_query(call.id, "ᴇʀʀᴏʀ ᴅᴇʟᴇᴛɪɴɢ.", show_alert=True)

def logs_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "⚠️ ᴘᴇʀᴍɪꜱꜱɪᴏɴ ᴅᴇɴɪᴇᴅ.", show_alert=True)
            return

        user_files_list = user_files.get(script_owner_id, [])
        if not any(f[0] == file_name for f in user_files_list):
            bot.answer_callback_query(call.id, "⚠️ ꜰɪʟᴇ ɴᴏᴛ ꜰᴏᴜɴᴅ.", show_alert=True)
            check_files_callback(call)
            return

        user_folder = get_user_folder(script_owner_id)
        log_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        if not os.path.exists(log_path):
            bot.answer_callback_query(call.id, f"⚠️ ɴᴏ ʟᴏɢꜱ ꜰᴏᴜɴᴅ ꜰᴏʀ '{file_name}'.", show_alert=True)
            return

        bot.answer_callback_query(call.id)
        try:
            log_content = ""
            file_size = os.path.getsize(log_path)
            max_log_kb = 100
            max_tg_msg = 4096
            if file_size == 0:
                log_content = "(ʟᴏɢ ꜰɪʟᴇ ᴇᴍᴘᴛʏ)"
            elif file_size > max_log_kb * 1024:
                with open(log_path, 'rb') as f:
                    f.seek(-max_log_kb * 1024, os.SEEK_END)
                    log_bytes = f.read()
                log_content = log_bytes.decode('utf-8', errors='ignore')
                log_content = f"(ʟᴀꜱᴛ {max_log_kb} ᴋʙ)\n...\n" + log_content
            else:
                with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
                    log_content = f.read()

            if len(log_content) > max_tg_msg:
                log_content = log_content[-max_tg_msg:]
                first_nl = log_content.find('\n')
                if first_nl != -1:
                    log_content = "...\n" + log_content[first_nl + 1:]
                else:
                    log_content = "...\n" + log_content
            if not log_content.strip():
                log_content = "(ɴᴏ ᴠɪꜱɪʙʟᴇ ᴄᴏɴᴛᴇɴᴛ)"

            bot.send_message(chat_id_for_reply, f"📄 ʟᴏɢꜱ ꜰᴏʀ `{file_name}` (ᴜꜱᴇʀ `{script_owner_id}`):\n```\n{log_content}\n```", parse_mode='Markdown')
        except Exception as e:
            logger.error(f"Error reading/sending log: {e}", exc_info=True)
            bot.send_message(chat_id_for_reply, f"❌ ᴇʀʀᴏʀ ʀᴇᴀᴅɪɴɢ ʟᴏɢꜱ ꜰᴏʀ `{file_name}`.")
    except Exception as e:
        logger.error(f"Error in logs_bot_callback: {e}", exc_info=True)
        bot.answer_callback_query(call.id, "ᴇʀʀᴏʀ ʀᴇᴀᴅɪɴɢ ʟᴏɢꜱ.", show_alert=True)

def speed_callback(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    start_cb_ping_time = time.time()
    try:
        bot.edit_message_text("🏓 ᴛᴇꜱᴛɪɴɢ ꜱᴘᴇᴇᴅ...", chat_id, call.message.message_id)
        bot.send_chat_action(chat_id, 'typing')
        response_time = round((time.time() - start_cb_ping_time) * 1000, 2)
        status = "🔓 ᴜɴʟᴏᴄᴋᴇᴅ" if not bot_locked else "🔐 ʟᴏᴄᴋᴇᴅ"
        if user_id == OWNER_ID:
            user_level = "👑 ᴏᴡɴᴇʀ"
        elif user_id in admin_ids:
            user_level = "🛡️ ᴀᴅᴍɪɴ"
        elif user_id in user_subscriptions and user_subscriptions[user_id].get('expiry', datetime.min) > datetime.now():
            user_level = "🌟 ᴘʀᴇᴍɪᴜᴍ"
        else:
            user_level = "👤 ꜰʀᴇᴇ ᴜꜱᴇʀ"
        speed_msg = f"""
⚡ ʙᴏᴛ ꜱᴘᴇᴇᴅ & ꜱᴛᴀᴛᴜꜱ:

⏱️ ʀᴇꜱᴘᴏɴꜱᴇ ᴛɪᴍᴇ: {response_time} ᴍꜱ
🔧 ꜱᴛᴀᴛᴜꜱ: {status}
👤 ʏᴏᴜʀ ʟᴇᴠᴇʟ: {user_level}
"""
        bot.answer_callback_query(call.id)
        bot.edit_message_text(speed_msg, chat_id, call.message.message_id, reply_markup=create_main_menu_inline(user_id))
    except Exception as e:
        logger.error(f"Error during speed test: {e}", exc_info=True)
        bot.answer_callback_query(call.id, "ᴀɴ ᴇʀʀᴏʀ ᴏᴄᴄᴜʀʀᴇᴅ ᴡʜɪʟᴇ ᴛᴇꜱᴛɪɴɢ ꜱᴘᴇᴇᴅ.", show_alert=True)
        try:
            bot.edit_message_text("✨ ᴍᴀɪɴ ᴍᴇɴᴜ", chat_id, call.message.message_id, reply_markup=create_main_menu_inline(user_id))
        except Exception:
            pass

def back_to_main_callback(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    limit_str = str(file_limit) if file_limit != float('inf') else "ᴜɴʟɪᴍɪᴛᴇᴅ"
    expiry_info = ""
    if user_id == OWNER_ID:
        user_status = "👑 ᴏᴡɴᴇʀ"
    elif user_id in admin_ids:
        user_status = "🛡️ ᴀᴅᴍɪɴ"
    elif user_id in user_subscriptions:
        expiry_date = user_subscriptions[user_id].get('expiry')
        if expiry_date and expiry_date > datetime.now():
            user_status = "🌟 ᴘʀᴇᴍɪᴜᴍ"
            days_left = (expiry_date - datetime.now()).days
            expiry_info = f"\n📅 ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ᴇxᴘɪʀᴇꜱ ɪɴ: {days_left} ᴅᴀʏꜱ"
        else:
            user_status = "👤 ꜰʀᴇᴇ ᴜꜱᴇʀ (ᴇxᴘɪʀᴇᴅ)"
    else:
        user_status = "👤 ꜰʀᴇᴇ ᴜꜱᴇʀ"
    main_menu_text = f"""
✨ ᴡᴇʟᴄᴏᴍᴇ ʙᴀᴄᴋ, {call.from_user.first_name}!

🆔 ɪᴅ: `{user_id}`
🎭 ꜱᴛᴀᴛᴜꜱ: {user_status}{expiry_info}
📦 ꜰɪʟᴇꜱ: {current_files} / {limit_str}

ꜱᴇʟᴇᴄᴛ ᴀɴ ᴏᴘᴛɪᴏɴ ʙᴇʟᴏᴡ:
"""
    try:
        bot.answer_callback_query(call.id)
        bot.edit_message_text(main_menu_text, chat_id, call.message.message_id,
                              reply_markup=create_main_menu_inline(user_id), parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error handling back_to_main: {e}", exc_info=True)

def ai_assistant_callback(call):
    bot.answer_callback_query(call.id)
    try:
        bot.edit_message_text("🤖 ᴀᴛx ᴀɪ ᴀꜱꜱɪꜱᴛᴀɴᴛ\n\nɪ'ᴍ ʜᴇʀᴇ ᴛᴏ ʜᴇʟᴘ ʏᴏᴜ ᴡɪᴛʜ:\n• ᴄᴏᴅɪɴɢ Qᴜᴇꜱᴛɪᴏɴꜱ\n• ʙᴏᴛ ᴅᴇᴠᴇʟᴏᴘᴍᴇɴᴛ\n• ᴛʀᴏᴜʙʟᴇꜱʜᴏᴏᴛɪɴɢ\n• ɢᴇɴᴇʀᴀʟ ɢᴜɪᴅᴀɴᴄᴇ\n\nꜱᴇʟᴇᴄᴛ ᴀɴ ᴏᴘᴛɪᴏɴ ʙᴇʟᴏᴡ:", call.message.chat.id, call.message.message_id, reply_markup=create_ai_assistant_menu())
    except Exception as e:
        logger.error(f"Error showing AI menu: {e}")

def ask_ai_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "🤖 ᴡʜᴀᴛ ᴡᴏᴜʟᴅ ʏᴏᴜ ʟɪᴋᴇ ᴛᴏ ᴀꜱᴋ? ᴛʏᴘᴇ ʏᴏᴜʀ Qᴜᴇꜱᴛɪᴏɴ:")
    bot.register_next_step_handler(msg, process_ai_question, call.from_user.id)

def process_ai_question(message, user_id):
    if message.text.lower() == '/cancel':
        bot.reply_to(message, "❌ ᴄᴀɴᴄᴇʟʟᴇᴅ.")
        return
    
    bot.send_chat_action(message.chat.id, 'typing')
    reply_msg = bot.reply_to(message, "🤖 ᴛʜɪɴᴋɪɴɢ...")
    
    ai_response = ask_groq_ai(message.text, f"User ID: {user_id}")
    
    formatted_response = f"""
🤖 **ᴀᴛx ᴀɪ ʀᴇꜱᴘᴏɴꜱᴇ:**

{ai_response}

💡 *ɴᴇᴇᴅ ᴍᴏʀᴇ ʜᴇʟᴘ?* ᴊᴜꜱᴛ ᴀꜱᴋ ᴀɢᴀɪɴ!
"""
    
    bot.edit_message_text(formatted_response, message.chat.id, reply_msg.message_id, parse_mode='Markdown')

def process_broadcast_message(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.reply_to(message, "⚠️ ʏᴏᴜ ᴀʀᴇ ɴᴏᴛ ᴀᴜᴛʜᴏʀɪᴢᴇᴅ.")
        return
    if message.text and message.text.lower() == '/cancel':
        bot.reply_to(message, "ʙʀᴏᴀᴅᴄᴀꜱᴛ ᴄᴀɴᴄᴇʟʟᴇᴅ.")
        return

    broadcast_content = message.text
    if not broadcast_content and not (message.photo or message.video or message.document or message.sticker or message.voice or message.audio):
        bot.reply_to(message, "⚠️ ɴᴏ ʙʀᴏᴀᴅᴄᴀꜱᴛ ᴄᴏɴᴛᴇɴᴛ. ꜱᴇɴᴅ ᴀ ᴍᴇꜱꜱᴀɢᴇ ᴏʀ ᴍᴇᴅɪᴀ, ᴏʀ /ᴄᴀɴᴄᴇʟ.")
        msg = bot.send_message(message.chat.id, "📢 ꜱᴇɴᴅ ᴍᴇ ᴛʜᴇ ʙʀᴏᴀᴅᴄᴀꜱᴛ ᴍᴇꜱꜱᴀɢᴇ ᴏʀ /ᴄᴀɴᴄᴇʟ.")
        bot.register_next_step_handler(msg, process_broadcast_message)
        return

    target_count = get_total_users_count()
    markup = types.InlineKeyboardMarkup()
    markup.row(types.InlineKeyboardButton("✅ ᴄᴏɴꜰɪʀᴍ & ꜱᴇɴᴅ", callback_data=f"confirm_broadcast_{message.message_id}"),
               types.InlineKeyboardButton("❌ ᴄᴀɴᴄᴇʟ", callback_data="cancel_broadcast"))

    preview_text = broadcast_content[:1000].strip() if broadcast_content else "(ᴍᴇᴅɪᴀ ᴄᴏɴᴛᴇɴᴛ)"
    bot.reply_to(message, f"⚠️ ᴄᴏɴꜰɪʀᴍ ʙʀᴏᴀᴅᴄᴀꜱᴛ:\n\n```\n{preview_text}\n```\nᴛᴏ **{target_count}** ᴜꜱᴇʀꜱ. ᴄᴏɴꜰɪʀᴍ?", reply_markup=markup, parse_mode='Markdown')

def handle_confirm_broadcast(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    if user_id not in admin_ids:
        bot.answer_callback_query(call.id, "⚠️ ᴀᴅᴍɪɴ ᴏɴʟʏ.", show_alert=True)
        return
    try:
        original_message = call.message.reply_to_message
        if not original_message:
            raise ValueError("ɴᴏ ᴏʀɪɢɪɴᴀʟ ᴍᴇꜱꜱᴀɢᴇ ᴏʀ ᴄᴏɴᴛᴇɴᴛ.")

        broadcast_text = None
        broadcast_photo_id = None
        broadcast_video_id = None

        if original_message.text:
            broadcast_text = original_message.text
        elif original_message.photo:
            broadcast_photo_id = original_message.photo[-1].file_id
        elif original_message.video:
            broadcast_video_id = original_message.video.file_id
        else:
            raise ValueError("ᴄᴏɴᴛᴇɴᴛ ɴᴏᴛ ᴛᴇxᴛ ᴏʀ ꜱᴜᴘᴘᴏʀᴛᴇᴅ ᴍᴇᴅɪᴀ.")

        bot.answer_callback_query(call.id, "🔄 ꜱᴛᴀʀᴛɪɴɢ ʙʀᴏᴀᴅᴄᴀꜱᴛ...")
        bot.edit_message_text(f"📢 ʙʀᴏᴀᴅᴄᴀꜱᴛɪɴɢ ᴛᴏ {get_total_users_count()} ᴜꜱᴇʀꜱ...",
                              chat_id, call.message.message_id, reply_markup=None)
        thread = threading.Thread(target=execute_broadcast, args=(
            broadcast_text, broadcast_photo_id, broadcast_video_id,
            original_message.caption if (broadcast_photo_id or broadcast_video_id) else None,
            chat_id))
        thread.start()
    except Exception as e:
        logger.error(f"Error in handle_confirm_broadcast: {e}", exc_info=True)
        bot.edit_message_text("❌ ᴀɴ ᴇʀʀᴏʀ ᴏᴄᴄᴜʀʀᴇᴅ ᴄᴏɴꜰɪʀᴍɪɴɢ ʙʀᴏᴀᴅᴄᴀꜱᴛ.", chat_id, call.message.message_id, reply_markup=None)

def handle_cancel_broadcast(call):
    bot.answer_callback_query(call.id, "ʙʀᴏᴀᴅᴄᴀꜱᴛ ᴄᴀɴᴄᴇʟʟᴇᴅ.")
    bot.delete_message(call.message.chat.id, call.message.message_id)
    if call.message.reply_to_message:
        try:
            bot.delete_message(call.message.chat.id, call.message.reply_to_message.message_id)
        except Exception:
            pass

def execute_broadcast(broadcast_text, photo_id, video_id, caption, admin_chat_id):
    sent_count = 0
    failed_count = 0
    blocked_count = 0
    start_exec_time = time.time()
    
    # Get users from both MongoDB and active_users
    users_to_broadcast = set()
    if mongo_users is not None:
        try:
            mongo_user_ids = [doc['user_id'] for doc in mongo_users.find({}, {'user_id': 1})]
            users_to_broadcast.update(mongo_user_ids)
        except Exception as e:
            logger.error(f"Error getting users from MongoDB: {e}")
    
    # Add active users from SQLite
    users_to_broadcast.update(active_users)
    
    users_to_broadcast = list(users_to_broadcast)
    total_users = len(users_to_broadcast)
    
    if total_users == 0:
        bot.send_message(admin_chat_id, "❌ ɴᴏ ᴜꜱᴇʀꜱ ᴛᴏ ʙʀᴏᴀᴅᴄᴀꜱᴛ.")
        return
    
    logger.info(f"Executing broadcast to {total_users} users.")
    batch_size = 25
    delay_batches = 1.5

    for i, user_id_bc in enumerate(users_to_broadcast):
        try:
            if broadcast_text:
                bot.send_message(user_id_bc, broadcast_text, parse_mode='Markdown')
            elif photo_id:
                bot.send_photo(user_id_bc, photo_id, caption=caption, parse_mode='Markdown' if caption else None)
            elif video_id:
                bot.send_video(user_id_bc, video_id, caption=caption, parse_mode='Markdown' if caption else None)
            sent_count += 1
        except telebot.apihelper.ApiTelegramException as e:
            err_desc = str(e).lower()
            if any(s in err_desc for s in ["bot was blocked", "user is deactivated", "chat not found", "kicked from", "restricted"]):
                blocked_count += 1
            elif "flood control" in err_desc or "too many requests" in err_desc:
                retry_after = 5
                match = re.search(r"retry after (\d+)", err_desc)
                if match:
                    retry_after = int(match.group(1)) + 1
                time.sleep(retry_after)
                try:
                    if broadcast_text:
                        bot.send_message(user_id_bc, broadcast_text, parse_mode='Markdown')
                    elif photo_id:
                        bot.send_photo(user_id_bc, photo_id, caption=caption, parse_mode='Markdown' if caption else None)
                    elif video_id:
                        bot.send_video(user_id_bc, video_id, caption=caption, parse_mode='Markdown' if caption else None)
                    sent_count += 1
                except Exception:
                    failed_count += 1
            else:
                failed_count += 1
        except Exception:
            failed_count += 1

        if (i + 1) % batch_size == 0 and i < total_users - 1:
            time.sleep(delay_batches)
        elif i % 5 == 0:
            time.sleep(0.2)

    duration = round(time.time() - start_exec_time, 2)
    result_msg = (f"📢 ʙʀᴏᴀᴅᴄᴀꜱᴛ ᴄᴏᴍᴘʟᴇᴛᴇ!\n\n✅ ꜱᴇɴᴛ: {sent_count}\n❌ ꜰᴀɪʟᴇᴅ: {failed_count}\n"
                  f"🚫 ʙʟᴏᴄᴋᴇᴅ/ɪɴᴀᴄᴛɪᴠᴇ: {blocked_count}\n👥 ᴛᴏᴛᴀʟ: {total_users}\n⏱️ ᴅᴜʀᴀᴛɪᴏɴ: {duration}ꜱ")
    logger.info(result_msg)
    try:
        bot.send_message(admin_chat_id, result_msg)
    except Exception as e:
        logger.error(f"Failed to send broadcast result to admin: {e}")

def admin_panel_callback(call):
    bot.answer_callback_query(call.id)
    try:
        bot.edit_message_text("😎 ᴀᴅᴍɪɴ ᴘᴀɴᴇʟ\nꜱᴇʟᴇᴄᴛ ᴀɴ ᴏᴘᴛɪᴏɴ:",
                              call.message.chat.id, call.message.message_id, reply_markup=create_admin_panel())
    except Exception as e:
        logger.error(f"Error showing admin panel: {e}")

def add_admin_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "👑 ꜱᴇɴᴅ ᴜꜱᴇʀ ɪᴅ ᴛᴏ ᴀᴅᴅ ᴀꜱ ᴀᴅᴍɪɴ.\n/ᴄᴀɴᴄᴇʟ ᴛᴏ ᴄᴀɴᴄᴇʟ.")
    bot.register_next_step_handler(msg, process_add_admin_id)

def process_add_admin_id(message):
    owner_id_check = message.from_user.id
    if owner_id_check != OWNER_ID:
        bot.reply_to(message, "⚠️ ᴏᴡɴᴇʀ ᴏɴʟʏ.")
        return
    if message.text.lower() == '/cancel':
        bot.reply_to(message, "ᴀᴅᴍɪɴ ᴀᴅᴅɪᴛɪᴏɴ ᴄᴀɴᴄᴇʟʟᴇᴅ.")
        return
    try:
        new_admin_id = int(message.text.strip())
        if new_admin_id <= 0:
            raise ValueError("ɪɴᴠᴀʟɪᴅ ᴜꜱᴇʀ ɪᴅ")
        if new_admin_id == OWNER_ID:
            bot.reply_to(message, "⚠️ ᴏᴡɴᴇʀ ɪꜱ ᴀʟʀᴇᴀᴅʏ ᴏᴡɴᴇʀ.")
            return
        if new_admin_id in admin_ids:
            bot.reply_to(message, f"⚠️ ᴜꜱᴇʀ `{new_admin_id}` ɪꜱ ᴀʟʀᴇᴀᴅʏ ᴀᴅᴍɪɴ.")
            return
        add_admin_db(new_admin_id)
        logger.warning(f"Admin {new_admin_id} added by Owner {owner_id_check}.")
        bot.reply_to(message, f"✅ ᴜꜱᴇʀ `{new_admin_id}` ᴀᴅᴅᴇᴅ ᴀꜱ ᴀᴅᴍɪɴ.")
        try:
            bot.send_message(new_admin_id, "🎉 ᴄᴏɴɢʀᴀᴛᴜʟᴀᴛɪᴏɴꜱ! ʏᴏᴜ ᴀʀᴇ ɴᴏᴡ ᴀɴ ᴀᴅᴍɪɴ.")
        except Exception as e:
            logger.error(f"Failed to notify new admin: {e}")
    except ValueError:
        bot.reply_to(message, "⚠️ ɪɴᴠᴀʟɪᴅ ᴜꜱᴇʀ ɪᴅ. ꜱᴇɴᴅ ᴀ ɴᴜᴍᴇʀɪᴄ ɪᴅ ᴏʀ /ᴄᴀɴᴄᴇʟ.")
        msg = bot.send_message(message.chat.id, "👑 ꜱᴇɴᴅ ᴜꜱᴇʀ ɪᴅ ᴏʀ /ᴄᴀɴᴄᴇʟ.")
        bot.register_next_step_handler(msg, process_add_admin_id)
    except Exception as e:
        logger.error(f"Error processing add admin: {e}", exc_info=True)
        bot.reply_to(message, "❌ ᴇʀʀᴏʀ.")

def remove_admin_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "👑 ꜱᴇɴᴅ ᴀᴅᴍɪɴ ɪᴅ ᴛᴏ ʀᴇᴍᴏᴠᴇ.\n/ᴄᴀɴᴄᴇʟ ᴛᴏ ᴄᴀɴᴄᴇʟ.")
    bot.register_next_step_handler(msg, process_remove_admin_id)

def process_remove_admin_id(message):
    owner_id_check = message.from_user.id
    if owner_id_check != OWNER_ID:
        bot.reply_to(message, "⚠️ ᴏᴡɴᴇʀ ᴏɴʟʏ.")
        return
    if message.text.lower() == '/cancel':
        bot.reply_to(message, "ᴀᴅᴍɪɴ ʀᴇᴍᴏᴠᴀʟ ᴄᴀɴᴄᴇʟʟᴇᴅ.")
        return
    try:
        admin_id_remove = int(message.text.strip())
        if admin_id_remove <= 0:
            raise ValueError("ɪɴᴠᴀʟɪᴅ ᴜꜱᴇʀ ɪᴅ")
        if admin_id_remove == OWNER_ID:
            bot.reply_to(message, "⚠️ ᴄᴀɴɴᴏᴛ ʀᴇᴍᴏᴠᴇ ᴏᴡɴᴇʀ.")
            return
        if admin_id_remove not in admin_ids:
            bot.reply_to(message, f"⚠️ ᴜꜱᴇʀ `{admin_id_remove}` ɪꜱ ɴᴏᴛ ᴀɴ ᴀᴅᴍɪɴ.")
            return
        if remove_admin_db(admin_id_remove):
            logger.warning(f"Admin {admin_id_remove} removed by Owner {owner_id_check}.")
            bot.reply_to(message, f"✅ ᴀᴅᴍɪɴ `{admin_id_remove}` ʀᴇᴍᴏᴠᴇᴅ.")
            try:
                bot.send_message(admin_id_remove, "ℹ️ ʏᴏᴜʀ ᴀᴅᴍɪɴ ᴘʀɪᴠɪʟᴇɢᴇꜱ ʜᴀᴠᴇ ʙᴇᴇɴ ʀᴇᴍᴏᴠᴇᴅ.")
            except Exception as e:
                logger.error(f"Failed to notify removed admin: {e}")
        else:
            bot.reply_to(message, f"❌ ꜰᴀɪʟᴇᴅ ᴛᴏ ʀᴇᴍᴏᴠᴇ ᴀᴅᴍɪɴ `{admin_id_remove}`.")
    except ValueError:
        bot.reply_to(message, "⚠️ ɪɴᴠᴀʟɪᴅ ᴜꜱᴇʀ ɪᴅ. ꜱᴇɴᴅ ᴀ ɴᴜᴍᴇʀɪᴄ ɪᴅ ᴏʀ /ᴄᴀɴᴄᴇʟ.")
        msg = bot.send_message(message.chat.id, "👑 ꜱᴇɴᴅ ᴀᴅᴍɪɴ ɪᴅ ᴏʀ /ᴄᴀɴᴄᴇʟ.")
        bot.register_next_step_handler(msg, process_remove_admin_id)
    except Exception as e:
        logger.error(f"Error processing remove admin: {e}", exc_info=True)
        bot.reply_to(message, "❌ ᴇʀʀᴏʀ.")

def list_admins_callback(call):
    bot.answer_callback_query(call.id)
    try:
        admin_list_str = "\n".join(f"- `{aid}` {'(ᴏᴡɴᴇʀ)' if aid == OWNER_ID else ''}" for aid in sorted(list(admin_ids)))
        if not admin_list_str:
            admin_list_str = "(ɴᴏ ᴀᴅᴍɪɴꜱ ꜰᴏᴜɴᴅ!)"
        bot.edit_message_text(f"👑 ᴀᴅᴍɪɴꜱ ʟɪꜱᴛ:\n\n{admin_list_str}", call.message.chat.id,
                              call.message.message_id, reply_markup=create_admin_panel(), parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error listing admins: {e}")

def add_subscription_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "🎫 ꜱᴇɴᴅ ᴜꜱᴇʀ ɪᴅ & ᴅᴀʏꜱ (ᴇ.ɢ., `12345678 30`).\n/ᴄᴀɴᴄᴇʟ ᴛᴏ ᴄᴀɴᴄᴇʟ.")
    bot.register_next_step_handler(msg, process_add_subscription_details)

def process_add_subscription_details(message):
    admin_id_check = message.from_user.id
    if admin_id_check not in admin_ids:
        bot.reply_to(message, "⚠️ ɴᴏᴛ ᴀᴜᴛʜᴏʀɪᴢᴇᴅ.")
        return
    if message.text.lower() == '/cancel':
        bot.reply_to(message, "ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ᴀᴅᴅɪᴛɪᴏɴ ᴄᴀɴᴄᴇʟʟᴇᴅ.")
        return
    try:
        parts = message.text.split()
        if len(parts) != 2:
            raise ValueError("ɪɴᴄᴏʀʀᴇᴄᴛ ꜰᴏʀᴍᴀᴛ")
        sub_user_id = int(parts[0].strip())
        days = int(parts[1].strip())
        if sub_user_id <= 0 or days <= 0:
            raise ValueError("ɪɴᴠᴀʟɪᴅ ᴜꜱᴇʀ ɪᴅ/ᴅᴀʏꜱ")

        current_expiry = user_subscriptions.get(sub_user_id, {}).get('expiry')
        start_date_new_sub = datetime.now()
        if current_expiry and current_expiry > start_date_new_sub:
            start_date_new_sub = current_expiry
        new_expiry = start_date_new_sub + timedelta(days=days)
        save_subscription(sub_user_id, new_expiry)

        logger.info(f"Sub for {sub_user_id} by admin {admin_id_check}. Expiry: {new_expiry:%Y-%m-%d}")
        bot.reply_to(message, f"✅ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ꜰᴏʀ `{sub_user_id}` ꜰᴏʀ {days} ᴅᴀʏꜱ.\nᴇxᴘɪʀʏ: {new_expiry:%Y-%m-%d}")
        try:
            bot.send_message(sub_user_id, f"🎉 ʏᴏᴜʀ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ʜᴀꜱ ʙᴇᴇɴ ᴀᴅᴅᴇᴅ/ᴇxᴛᴇɴᴅᴇᴅ ꜰᴏʀ {days} ᴅᴀʏꜱ! ᴇxᴘɪʀʇꜱ: {new_expiry:%Y-%m-%d}.")
        except Exception as e:
            logger.error(f"Failed to notify user: {e}")
    except ValueError as e:
        bot.reply_to(message, f"⚠️ ɪɴᴠᴀʟɪᴅ: {e}. ꜰᴏʀᴍᴀᴛ: `ɪᴅ ᴅᴀʏꜱ` ᴏʀ /ᴄᴀɴᴄᴇʟ.")
        msg = bot.send_message(message.chat.id, "🎫 ꜱᴇɴᴅ ᴜꜱᴇʀ ɪᴅ & ᴅᴀʏꜱ, ᴏʀ /ᴄᴀɴᴄᴇʟ.")
        bot.register_next_step_handler(msg, process_add_subscription_details)
    except Exception as e:
        logger.error(f"Error processing add sub: {e}", exc_info=True)
        bot.reply_to(message, "❌ ᴇʀʀᴏʀ.")

def remove_subscription_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "🎫 ꜱᴇɴᴅ ᴜꜱᴇʀ ɪᴅ ᴛᴏ ʀᴇᴍᴏᴠᴇ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ.\n/ᴄᴀɴᴄᴇʟ ᴛᴏ ᴄᴀɴᴄᴇʟ.")
    bot.register_next_step_handler(msg, process_remove_subscription_id)

def process_remove_subscription_id(message):
    admin_id_check = message.from_user.id
    if admin_id_check not in admin_ids:
        bot.reply_to(message, "⚠️ ɴᴏᴛ ᴀᴜᴛʜᴏʀɪᴢᴇᴅ.")
        return
    if message.text.lower() == '/cancel':
        bot.reply_to(message, "ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ʀᴇᴍᴏᴠᴀʟ ᴄᴀɴᴄᴇʟʟᴇᴅ.")
        return
    try:
        sub_user_id_remove = int(message.text.strip())
        if sub_user_id_remove <= 0:
            raise ValueError("ɪɴᴠᴀʟɪᴅ ᴜꜱᴇʀ ɪᴅ")
        if sub_user_id_remove not in user_subscriptions:
            bot.reply_to(message, f"⚠️ ᴜꜱᴇʀ `{sub_user_id_remove}` ʜᴀꜱ ɴᴏ ᴀᴄᴛɪᴠᴇ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ.")
            return
        remove_subscription_db(sub_user_id_remove)
        logger.warning(f"Sub removed for {sub_user_id_remove} by admin {admin_id_check}.")
        bot.reply_to(message, f"✅ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ʀᴇᴍᴏᴠᴇᴅ ꜰᴏʀ `{sub_user_id_remove}`.")
        try:
            bot.send_message(sub_user_id_remove, "ℹ️ ʏᴏᴜʀ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ʜᴀꜱ ʙᴇᴇɴ ʀᴇᴍᴏᴠᴇᴅ ʙʏ ᴀᴅᴍɪɴ.")
        except Exception as e:
            logger.error(f"Failed to notify user: {e}")
    except ValueError:
        bot.reply_to(message, "⚠️ ɪɴᴠᴀʟɪᴅ ᴜꜱᴇʀ ɪᴅ. ꜱᴇɴᴅ ᴀ ɴᴜᴍᴇʀɪᴄ ɪᴅ ᴏʀ /ᴄᴀɴᴄᴇʟ.")
        msg = bot.send_message(message.chat.id, "🎫 ꜱᴇɴᴅ ᴜꜱᴇʀ ɪᴅ ᴏʀ /ᴄᴀɴᴄᴇʟ.")
        bot.register_next_step_handler(msg, process_remove_subscription_id)
    except Exception as e:
        logger.error(f"Error processing remove sub: {e}", exc_info=True)
        bot.reply_to(message, "❌ ᴇʀʀᴏʀ.")

def check_subscription_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "🎫 ꜱᴇɴᴅ ᴜꜱᴇʀ ɪᴅ ᴛᴏ ᴄʜᴇᴄᴋ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ.\n/ᴄᴀɴᴄᴇʟ ᴛᴏ ᴄᴀɴᴄᴇʟ.")
    bot.register_next_step_handler(msg, process_check_subscription_id)

def process_check_subscription_id(message):
    admin_id_check = message.from_user.id
    if admin_id_check not in admin_ids:
        bot.reply_to(message, "⚠️ ɴᴏᴛ ᴀᴜᴛʜᴏʀɪᴢᴇᴅ.")
        return
    if message.text.lower() == '/cancel':
        bot.reply_to(message, "ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ᴄʜᴇᴄᴋ ᴄᴀɴᴄᴇʟʟᴇᴅ.")
        return
    try:
        sub_user_id_check = int(message.text.strip())
        if sub_user_id_check <= 0:
            raise ValueError("ɪɴᴠᴀʟɪᴅ ᴜꜱᴇʀ ɪᴅ")
        if sub_user_id_check in user_subscriptions:
            expiry_dt = user_subscriptions[sub_user_id_check].get('expiry')
            if expiry_dt:
                if expiry_dt > datetime.now():
                    days_left = (expiry_dt - datetime.now()).days
                    bot.reply_to(message, f"✅ ᴜꜱᴇʀ `{sub_user_id_check}` ʜᴀꜱ ᴀᴄᴛɪᴠᴇ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ.\nᴇxᴘɪʀʏ: {expiry_dt:%Y-%m-%d %H:%M:%S} ({days_left} ᴅᴀʏꜱ ʟᴇꜰᴛ).")
                else:
                    bot.reply_to(message, f"⚠️ ᴜꜱᴇʀ `{sub_user_id_check}`'ꜱ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ᴇxᴘɪʀᴇᴅ ({expiry_dt:%Y-%m-%d %H:%M:%S}).")
                    remove_subscription_db(sub_user_id_check)
            else:
                bot.reply_to(message, f"⚠️ ᴜꜱᴇʀ `{sub_user_id_check}` ʜᴀꜱ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ʙᴜᴛ ɴᴏ ᴇxᴘɪʀʏ ᴅᴀᴛᴇ.")
        else:
            bot.reply_to(message, f"ℹ️ ᴜꜱᴇʀ `{sub_user_id_check}` ʜᴀꜱ ɴᴏ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ.")
    except ValueError:
        bot.reply_to(message, "⚠️ ɪɴᴠᴀʟɪᴅ ᴜꜱᴇʀ ɪᴅ. ꜱᴇɴᴅ ᴀ ɴᴜᴍᴇʀɪᴄ ɪᴅ ᴏʀ /ᴄᴀɴᴄᴇʟ.")
        msg = bot.send_message(message.chat.id, "🎫 ꜱᴇɴᴅ ᴜꜱᴇʀ ɪᴅ ᴏʀ /ᴄᴀɴᴄᴇʟ.")
        bot.register_next_step_handler(msg, process_check_subscription_id)
    except Exception as e:
        logger.error(f"Error processing check sub: {e}", exc_info=True)
        bot.reply_to(message, "❌ ᴇʀʀᴏʀ.")

# ========== CLEANUP ==========
def cleanup():
    logger.warning("ꜱʜᴜᴛᴛɪɴɢ ᴅᴏᴡɴ. ꜱᴛᴏᴘᴘɪɴɢ ᴀʟʟ ʀᴜɴɴɪɴɢ ʙᴏᴛꜱ...")
    script_keys_to_stop = list(bot_scripts.keys())
    if not script_keys_to_stop:
        logger.info("ɴᴏ ʀᴜɴɴɪɴɢ ʙᴏᴛꜱ. ᴇxɪᴛɪɴɢ.")
        return
    logger.info(f"ꜱᴛᴏᴘᴘɪɴɢ {len(script_keys_to_stop)} ʙᴏᴛꜱ...")
    for key in script_keys_to_stop:
        if key in bot_scripts:
            kill_process_tree(bot_scripts[key])
    logger.warning("ᴀʟʟ ʙᴏᴛꜱ ꜱᴛᴏᴘᴘᴇᴅ.")
    if mongo_client:
        try:
            mongo_client.close()
            logger.info("ᴍᴏɴɢᴏᴅʙ ᴄᴏɴɴᴇᴄᴛɪᴏɴ ᴄʟᴏꜱᴇᴅ.")
        except Exception as e:
            logger.error(f"ᴇʀʀᴏʀ ᴄʟᴏꜱɪɴɢ ᴍᴏɴɢᴏᴅʙ: {e}")
atexit.register(cleanup)

# ========== MAIN EXECUTION ==========
if __name__ == '__main__':
    logger.info("=" * 40 + "\n🚀 ᴀᴛx ʙᴏᴛ ʜᴏꜱᴛ ꜱᴛᴀʀᴛɪɴɢ...\n" + 
                f"🔧 ᴘʏᴛʜᴏɴ: {sys.version.split()[0]}\n" +
                f"📂 ʙᴀꜱᴇ ᴅɪʀ: {BASE_DIR}\n📁 ᴜᴘʟᴏᴀᴅ ᴅɪʀ: {UPLOAD_BOTS_DIR}\n" +
                f"🗄️ ᴅᴀᴛᴀ ᴅɪʀ: {IROTECH_DIR}\n👑 ᴏᴡɴᴇʀ ɪᴅ: {OWNER_ID}\n🛡️ ᴀᴅᴍɪɴꜱ: {admin_ids}\n" +
                f"🤖 ᴀɪ ᴀꜱꜱɪꜱᴛᴀɴᴛ: {'✅ ᴇɴᴀʙʟᴇᴅ' if groq_client else '❌ ᴅɪꜱᴀʙʟᴇᴅ'}\n" +
                f"🗃️ ᴍᴏɴɢᴏᴅʙ: {'✅ ᴄᴏɴɴᴇᴄᴛᴇᴅ' if mongo_client else '❌ ᴅɪꜱᴄᴏɴɴᴇᴄᴛᴇᴅ'}\n" + "=" * 40)
    
    # Update all existing users to MongoDB
    if mongo_users is not None:
        try:
            for user_id in active_users:
                user_data = {
                    'user_id': user_id,
                    'first_seen': datetime.now(),
                    'last_seen': datetime.now(),
                    'updated_at': datetime.now()
                }
                save_user_to_mongo(user_data)
            logger.info(f"ᴜᴘᴅᴀᴛᴇᴅ {len(active_users)} ᴜꜱᴇʀꜱ ᴛᴏ ᴍᴏɴɢᴏᴅʙ.")
        except Exception as e:
            logger.error(f"ᴇʀʀᴏʀ ᴜᴘᴅᴀᴛɪɴɢ ᴜꜱᴇʀꜱ ᴛᴏ ᴍᴏɴɢᴏᴅʙ: {e}")
    
    keep_alive()
    logger.info("🔄 ꜱᴛᴀʀᴛɪɴɢ ʙᴏᴛ ᴘᴏʟʟɪɴɢ...")
    while True:
        try:
            bot.infinity_polling(logger_level=logging.INFO, timeout=60, long_polling_timeout=30)
        except requests.exceptions.ReadTimeout:
            logger.warning("ᴘᴏʟʟɪɴɢ ᴛɪᴍᴇᴏᴜᴛ. ʀᴇꜱᴛᴀʀᴛɪɴɢ ɪɴ 5ꜱ...")
            time.sleep(5)
        except requests.exceptions.ConnectionError as ce:
            logger.error(f"ᴘᴏʟʟɪɴɢ ᴄᴏɴɴᴇᴄᴛɪᴏɴ ᴇʀʀᴏʀ: {ce}. ʀᴇᴛʀʏɪɴɢ ɪɴ 15ꜱ...")
            time.sleep(15)
        except Exception as e:
            logger.critical(f"❌ ᴜɴᴇxᴘᴇᴄᴛᴇᴅ ᴘᴏʟʟɪɴɢ ᴇʀʀᴏʀ: {e}", exc_info=True)
            logger.info("ʀᴇꜱᴛᴀʀᴛɪɴɢ ʙᴏᴛ ᴘᴏʟʟɪɴɢ ɪɴ 30ꜱ...")
            time.sleep(30)
        finally:
            time.sleep(1)