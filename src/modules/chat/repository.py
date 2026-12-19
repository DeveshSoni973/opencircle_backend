from sqlalchemy import and_, or_
from sqlmodel import Session, col, select
from src.db.agents import Agent
from src.db.group_members import GroupMember
from src.db.groups import Group
from src.db.messages import Message
from src.db.providers import Provider


class ChatRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_group(self, group_id: str) -> Group | None:
        return self.session.get(Group, group_id)

    def get_group_agents(self, group_id: str) -> list[tuple[Agent, Provider]]:
        rows = self.session.exec(
            select(Agent, Provider)
            .join(GroupMember, col(GroupMember.agent_id) == Agent.id)
            .join(Provider, col(Provider.id) == Agent.provider_id)
            .where(GroupMember.group_id == group_id)
        ).all()
        return list(rows)

    def list_messages(self, group_id: str, include_silent: bool = False) -> list[Message]:
        query = select(Message).where(Message.group_id == group_id)
        if not include_silent:
            query = query.where(col(Message.is_silent).is_(False))
        return list(self.session.exec(query.order_by(col(Message.created_at))).all())

    def get_message(self, message_id: str) -> Message | None:
        return self.session.get(Message, message_id)

    def list_messages_page(
        self, group_id: str, limit: int, before: Message | None = None
    ) -> tuple[list[Message], bool]:
        """Return the newest visible messages older than `before`, ascending, and whether more exist."""
        query = select(Message).where(
            Message.group_id == group_id,
            col(Message.is_silent).is_(False),
        )
        if before is not None:
            query = query.where(
                or_(
                    col(Message.created_at) < before.created_at,
                    and_(
                        col(Message.created_at) == before.created_at,
                        col(Message.id) < before.id,
                    ),
                )
            )
        rows = list(
            self.session.exec(
                query.order_by(col(Message.created_at).desc(), col(Message.id).desc()).limit(limit + 1)
            ).all()
        )
        has_more = len(rows) > limit
        page = rows[:limit]
        page.reverse()
        return page, has_more

    def add_messages(self, messages: list[Message]) -> None:
        self.session.add_all(messages)
        self.session.commit()
