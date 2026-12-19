from src.modules.chat.schema import ChatMessage, ChatMessagePage, ChatSend
from src.modules.chat.service import ChatService


class ChatController:
    def __init__(self, service: ChatService):
        self.service = service

    async def send(self, group_id: str, data: ChatSend) -> ChatMessage:
        return await self.service.send(group_id, data.content)

    def list_messages(self, group_id: str, limit: int = 50, before: str | None = None) -> ChatMessagePage:
        messages, next_cursor = self.service.list_messages(group_id, limit=limit, before=before)
        return ChatMessagePage(
            items=[ChatMessage.model_validate(m) for m in messages],
            next_cursor=next_cursor,
        )
