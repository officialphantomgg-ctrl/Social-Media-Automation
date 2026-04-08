from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
import json
import time
import os
import requests

TOKEN = "8474338199:AAGTepJfZzhX-SI1_ruoxFsbFIGpBKnasv4"

DATA_FILE = "channels.json"

if not os.path.exists(DATA_FILE):
    with open(DATA_FILE,"w") as f:
        json.dump({},f)

def load_data():
    with open(DATA_FILE,"r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE,"w") as f:
        json.dump(data,f,indent=4)

def create_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(options=options)
    return driver

def get_youtube_short(channel):
    if "?" in channel:
        channel = channel.split("?")[0]
    if not channel.endswith("/shorts"):
        channel = channel + "/shorts"
    driver = create_driver()
    driver.get(channel)
    time.sleep(6)
    videos = driver.find_elements(By.XPATH,"//a[contains(@href,'/shorts/')]")
    if not videos:
        driver.quit()
        return "YouTube short not found"
    link = videos[0].get_attribute("href")
    driver.quit()
    return link

def get_instagram_reel(channel):
    driver = create_driver()
    driver.get(channel)
    time.sleep(6)
    reels = driver.find_elements(By.XPATH,"//a[contains(@href,'/reel/')]")
    if not reels:
        driver.quit()
        return "Instagram reel not found"
    link = reels[0].get_attribute("href")
    driver.quit()
    return link

def get_facebook_reel(channel):
    driver = create_driver()
    driver.get(channel)
    time.sleep(6)
    reels = driver.find_elements(By.XPATH,"//a[contains(@href,'/reel/')]")
    if not reels:
        driver.quit()
        return "Facebook reel not found"
    link = reels[0].get_attribute("href")
    driver.quit()
    return link

def get_tiktok_video(channel):
    username = channel.split("@")[1]
    url = f"https://www.tikwm.com/api/user/posts?unique_id={username}&count=1"
    r = requests.get(url).json()
    if not r["data"]:
        return "TikTok video not found"
    video_id = r["data"][0]["video_id"]
    return f"https://www.tiktok.com/@{username}/video/{video_id}"

# ==================== नए बटन (आपकी डिमांड के अनुसार) ====================
keyboard = [
    ["➕ CREATE SET", "🔗 ADD CHANNEL"],
    ["❌ SET DELETE", "🎬 PROVIDE LINK"]
]
markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

current_set = None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🤖 Bot Ready – Choose an option:", reply_markup=markup)

async def message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global current_set
    text = update.message.text
    data = load_data()

    # ------------------- CREATE SET -------------------
    if text == "➕ CREATE SET":
        new_num = len(data) + 1
        current_set = f"SET-{new_num}"
        data[current_set] = []
        save_data(data)
        await update.message.reply_text(f"✅ Set `{current_set}` created!\nNow use 'ADD CHANNEL' to add links.")

    # ------------------- ADD CHANNEL -------------------
    elif text == "🔗 ADD CHANNEL":
        if current_set is None:
            await update.message.reply_text("⚠️ First create a set using 'CREATE SET'.")
        else:
            await update.message.reply_text(f"📌 Adding channels to `{current_set}`.\nSend the channel link (YouTube/Instagram/Facebook/TikTok):")

    # ------------------- SET DELETE -------------------
    elif text == "❌ SET DELETE":
        if not data:
            await update.message.reply_text("⚠️ No sets to delete.")
            return
        sets_list = "\n".join(data.keys())
        await update.message.reply_text(f"🗑 Which set do you want to delete?\nSend the set name exactly as shown:\n{sets_list}")
        context.user_data['waiting_delete_set'] = True

    # ------------------- PROVIDE LINK -------------------
    elif text == "🎬 PROVIDE LINK":
        if not data:
            await update.message.reply_text("⚠️ No sets found. Create a set first.")
            return
        sets_list = "\n".join(data.keys())
        await update.message.reply_text(f"🎬 Which set's latest videos do you want?\nSend the set name:\n{sets_list}")
        context.user_data['waiting_provide_set'] = True

    # ------------------- Handle set name for DELETE -------------------
    elif context.user_data.get('waiting_delete_set'):
        if text in data:
            del data[text]
            save_data(data)
            await update.message.reply_text(f"🗑 Set `{text}` and all its channels deleted.")
        else:
            await update.message.reply_text(f"❌ Set `{text}` not found.")
        context.user_data['waiting_delete_set'] = False

    # ------------------- Handle set name for PROVIDE LINK -------------------
    elif context.user_data.get('waiting_provide_set'):
        if text in data:
            result = ""
            for c in data[text]:
                try:
                    if "youtube" in c:
                        result += get_youtube_short(c) + "\n\n"
                    elif "instagram" in c:
                        result += get_instagram_reel(c) + "\n\n"
                    elif "facebook" in c:
                        result += get_facebook_reel(c) + "\n\n"
                    elif "tiktok" in c:
                        result += get_tiktok_video(c) + "\n\n"
                except Exception as e:
                    result += f"Error fetching: {c}\n\n"
            if result == "":
                result = "No channels in this set."
            await update.message.reply_text(result)
        else:
            await update.message.reply_text(f"❌ Set `{text}` not found.")
        context.user_data['waiting_provide_set'] = False

    # ------------------- Handle channel link (for ADD CHANNEL) -------------------
    elif text.startswith("http"):
        if current_set is None:
            await update.message.reply_text("⚠️ Create a set first using 'CREATE SET'.")
        else:
            # Clean Instagram tracking parameters
            if "instagram.com" in text and "?" in text:
                text = text.split("?")[0]
            data[current_set].append(text)
            save_data(data)
            await update.message.reply_text(f"✅ Channel added to `{current_set}`.\nYou can add more or use 'PROVIDE LINK'.")

    # ------------------- Default (unknown command) -------------------
    else:
        await update.message.reply_text("❗ Please use the buttons from the menu.")

# ==================== FLASK KEEP_ALIVE (RENDER.COM के लिए) ====================
from flask import Flask
from threading import Thread

flask_app = Flask('')

@flask_app.route('/')
def home():
    return "Bot is running!"

def run_flask():
    flask_app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run_flask)
    t.start()

# ==================== MAIN ====================
if __name__ == "__main__":
    keep_alive()  # यह वेब सर्वर शुरू करेगा ताकि Render सोए नहीं
    
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT, message))
    app.run_polling()