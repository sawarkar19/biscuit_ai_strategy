# telegram_alert.py

import requests

# Replace with your bot token and chat ID
BOT_TOKEN = "7704823664:AAEHUXyJAkNNMFw6UAj_4US1G5-rJFADJA4"
CHAT_ID = "923267939"

def send_telegram_message(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message
    }

    try:
        response = requests.post(url, data=payload)
        if response.status_code == 200:
            print(f"📬 Telegram alert sent: {message}")
        else:
            print(f"⚠️ Failed to send alert: {response.text}")
    except Exception as e:
        print(f"❌ Error sending alert: {e}")

