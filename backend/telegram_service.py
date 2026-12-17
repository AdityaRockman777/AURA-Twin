
import os
import requests


def send_telegram(message: str) -> bool:
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not bot_token or not chat_id:
        print("Telegram not configured. Missing environment variables.")
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

    try:
        response = requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": message
            },
            timeout=10
        )

        response.raise_for_status()
        result = response.json()

        if result.get("ok"):
            print("Telegram notification sent successfully.")
            return True

        print(f"Telegram API error: {result}")
        return False

    except Exception as error:
        print(f"Telegram sending failed: {error}")
        return False
