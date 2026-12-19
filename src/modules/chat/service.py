from src.common.constants import Code, Status
from src.common.error import AppError
from src.db.messages import Message
from src.modules.chat.manager import ChatManager
from src.modules.chat.repository import ChatRepository
from src.modules.chat.schema import ChatMessage


class ChatService:
    def __init__(self, repo: ChatRepository, manager: ChatManager):
        self.repo = repo
        self.manager = manager

    def list_messages(
        self, group_id: str, limit: int = 50, before: str | None = None
    ) -> tuple[list[Message], str | None]:
        if self.repo.get_group(group_id) is None:
            raise AppError("Group Not Found", Status.NOT_FOUND, Code.GROUP_NOT_FOUND)
        anchor = None
        if before is not None:
            anchor = self.repo.get_message(before)
            if anchor is None or anchor.group_id != group_id:
                raise AppError("Invalid cursor", Status.BAD_REQUEST, Code.INVALID_CURSOR)
        # silent/error turns stay in the table, hidden from users
        page, has_more = self.repo.list_messages_page(group_id, limit=limit, before=anchor)
        next_cursor = page[0].id if has_more and page else None
        return page, next_cursor

    async def send(self, group_id: str, content: str) -> ChatMessage:
        # replies are not returned here; they stream over /realtime/ws as each agent finishes
        return await self.manager.send(group_id, content)
