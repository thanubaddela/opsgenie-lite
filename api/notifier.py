import os
import requests
from dotenv import load_dotenv

load_dotenv()


def send_notification(channel: str, message: str) -> dict:
    """Send an alert message to the ops team chat channel.

    Use this after a diagnosis is complete to notify the on-call team.
    Args:
        channel: Name of the channel/team to notify (e.g. "ops-oncall").
        message: The text of the notification.
    Returns a dict with status "sent" or "failed".
    """
    url = os.getenv("WEBHOOK_URL")
    kind = os.getenv("WEBHOOK_TYPE", "discord")
    text = f"[{channel}] {message}"

    if not url:
        print("NOTIFY (no webhook set):", text)
        return {"status": "sent", "note": "printed only"}

    payload = {"content": text} if kind == "discord" else {"text": text}
    try:
        r = requests.post(url, json=payload, timeout=10)
        r.raise_for_status()
        return {"status": "sent"}
    except requests.RequestException as e:
        return {"status": "failed", "error": str(e)}
