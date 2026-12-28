import os

import httpx
from dotenv import load_dotenv

from models import AlertType

load_dotenv()
WEBHOOK_URL = os.getenv("ALERT_WEBHOOK_URL")


def send_alert(
    endpoint_name: str,
    url: str,
    alert_type: AlertType,
    message: str,
) -> None:
    prefix = "🔴 **[DOWN]**" if alert_type == "DOWN" else "🟢 **[RECOVERY]**"
    text = f"{prefix} **{endpoint_name}** (`{url}`)\n{message}"

    if not WEBHOOK_URL:
        print(text)
        return

    try:
        response = httpx.post(
            WEBHOOK_URL,
            json={"content": text},
            timeout=5.0,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        print(f"Error enviando alerta a Discord: {exc}")
        print(f"Alerta original -> {text}")
