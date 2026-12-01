import httpx

from app.domain.errors import TelegramDeliveryFailed
from app.domain.ports import TelegramPort


class HttpxTelegram(TelegramPort):
    def __init__(self, bot_token: str, timeout: float = 5.0) -> None:
        self.base_url = f"https://api.telegram.org/bot{bot_token}"
        self.timeout = timeout

    def _post(
        self,
        method: str,
        payload: dict,
        files: dict | None = None,
        request_timeout: float | None = None,
    ) -> dict:
        try:
            with httpx.Client(timeout=request_timeout if request_timeout is not None else self.timeout) as client:
                if files:
                    response = client.post(f"{self.base_url}/{method}", data=payload, files=files)
                else:
                    response = client.post(f"{self.base_url}/{method}", json=payload)
        except httpx.HTTPError:
            raise TelegramDeliveryFailed("No fue posible contactar Telegram") from None
        if response.status_code >= 400:
            raise TelegramDeliveryFailed(f"Telegram respondió {response.status_code}")
        body = response.json()
        if not body.get("ok"):
            raise TelegramDeliveryFailed("Telegram rechazó la solicitud")
        return body["result"]

    def send_document(self, chat_id: str, filename: str, content: bytes, caption: str = "") -> dict:
        return self._post(
            "sendDocument",
            {"chat_id": chat_id, "caption": caption},
            files={"document": (filename, content)},
        )

    def send_message(self, chat_id: str, text: str, reply_markup: dict | None = None) -> dict:
        payload = {"chat_id": chat_id, "text": text}
        if reply_markup:
            payload["reply_markup"] = reply_markup
        return self._post("sendMessage", payload)

    def answer_callback(self, callback_query_id: str, text: str = "") -> dict:
        return self._post("answerCallbackQuery", {"callback_query_id": callback_query_id, "text": text})

    def get_updates(self, offset: int | None = None, timeout: int = 10) -> list[dict]:
        payload = {"timeout": timeout}
        if offset is not None:
            payload["offset"] = offset
        return self._post("getUpdates", payload, request_timeout=max(self.timeout, timeout + 5))

    def set_my_commands(self, commands: list[dict]) -> dict:
        return self._post("setMyCommands", {"commands": commands})

    def set_chat_menu_button(self, button: dict) -> dict:
        return self._post("setChatMenuButton", {"menu_button": button})
