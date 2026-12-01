from app.domain.ports import TelegramPort


class FakeTelegram(TelegramPort):
    def __init__(self) -> None:
        self.documents: list[dict] = []
        self.messages: list[dict] = []
        self.callbacks: list[dict] = []
        self.updates: list[dict] = []
        self.menu_button: dict | None = None

    def send_document(self, chat_id: str, filename: str, content: bytes, caption: str = "") -> dict:
        message = {
            "message_id": str(len(self.documents) + 1),
            "chat": {"id": chat_id},
            "filename": filename,
            "size": len(content),
            "caption": caption,
        }
        self.documents.append(message)
        return message

    def send_message(self, chat_id: str, text: str, reply_markup: dict | None = None) -> dict:
        message = {
            "message_id": str(len(self.messages) + 1),
            "chat": {"id": chat_id},
            "text": text,
            "reply_markup": reply_markup,
        }
        self.messages.append(message)
        return message

    def answer_callback(self, callback_query_id: str, text: str = "") -> dict:
        result = {"callback_query_id": callback_query_id, "text": text}
        self.callbacks.append(result)
        return result

    def get_updates(self, offset: int | None = None, timeout: int = 10) -> list[dict]:
        if offset is None:
            return list(self.updates)
        return [update for update in self.updates if int(update.get("update_id", 0)) >= offset]

    def set_my_commands(self, commands: list[dict]) -> dict:
        self.commands = commands
        return {"ok": True, "commands": commands}

    def set_chat_menu_button(self, button: dict) -> dict:
        self.menu_button = button
        return {"ok": True, "menu_button": button}
