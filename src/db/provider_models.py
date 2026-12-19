from sqlalchemy import UniqueConstraint
from sqlmodel import Field
from src.db.base import BaseTable
from src.db.providers import ProviderKey


class ProviderModel(BaseTable, table=True):
    __tablename__ = "provider_models"
    __table_args__ = (UniqueConstraint("provider_key", "model_id", name="uq_provider_model"),)

    provider_key: ProviderKey = Field(index=True)
    model_id: str
    label: str | None = Field(default=None)
