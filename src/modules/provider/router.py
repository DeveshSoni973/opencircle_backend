from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from src.db.db_connection import get_session
from src.db.provider_models import ProviderModel
from src.db.providers import ProviderKey
from src.modules.provider.controller import ProviderController
from src.modules.provider.dependencies import get_controller
from src.modules.provider.schema import (
    ProviderCreate,
    ProviderUpdate,
    ProviderRead,
    ProviderList,
    ProviderModelRead,
)

router = APIRouter(prefix="/providers", tags=["providers"])


@router.post("", status_code=201)
def create_provider(data: ProviderCreate, controller: ProviderController = Depends(get_controller)) -> ProviderRead:
    return controller.create(data)


@router.get("")
def list_providers(controller: ProviderController = Depends(get_controller)) -> list[ProviderList]:
    return controller.list_all()


@router.get("/models")
def list_default_models(
    provider_key: ProviderKey | None = None,
    session: Session = Depends(get_session),
) -> list[ProviderModelRead]:
    stmt = select(ProviderModel)
    if provider_key is not None:
        stmt = stmt.where(ProviderModel.provider_key == provider_key)
    stmt = stmt.order_by(ProviderModel.provider_key, ProviderModel.model_id)
    return [ProviderModelRead.model_validate(m) for m in session.exec(stmt).all()]


@router.get("/{provider_id}")
def get_provider(provider_id: str, controller: ProviderController = Depends(get_controller)) -> ProviderRead:
    return controller.get(provider_id)


@router.patch("/{provider_id}")
def update_provider(provider_id: str, data: ProviderUpdate, controller: ProviderController = Depends(get_controller)) -> ProviderRead:
    return controller.update(provider_id, data)


@router.delete("/{provider_id}", status_code=204)
def delete_provider(provider_id: str, controller: ProviderController = Depends(get_controller)) -> None:
    controller.delete(provider_id)