import ipaddress
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.config import config
from sqlalchemy.exc import IntegrityError
from src.common.error import AppError
from src.common.error_handler import app_error_handler, integrity_error_handler
from src.db.db_connection import create_db_and_tables
from src.db import providers, provider_models, agents, groups, group_members, messages  # noqa: F401  -- so create_all sees every table
from src.db.seed import seed_provider_models
from src.modules.provider import router as provider_router
from src.modules.agent import router as agent_router
from src.modules.group import router as group_router
from src.modules.chat import router as chat_router
from src.modules.realtime import router as realtime_router
from src.modules.chat.manager import chat_manager

logger = logging.getLogger(__name__)


def _is_loopback(host: str) -> bool:
  if host == "localhost":
    return True
  try:
    return ipaddress.ip_address(host).is_loopback
  except ValueError:
    return False


@asynccontextmanager
async def lifespan(app: FastAPI):
  create_db_and_tables()
  seed_provider_models()
  yield
  await chat_manager.shutdown()


app = FastAPI(lifespan=lifespan)
app.add_middleware(
  CORSMiddleware,
  allow_origins=config.server.cors_origins,
  allow_credentials=False,  # no auth/cookies: this is a local single-user app
  allow_methods=["*"],
  allow_headers=["*"],
)
app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(IntegrityError, integrity_error_handler)
app.include_router(provider_router)
app.include_router(agent_router)
app.include_router(group_router)
app.include_router(chat_router)
app.include_router(realtime_router)

@app.get("/")
def read_root():
  return {"Hello": "World"}


def main():
  if not _is_loopback(config.server.host):
    logger.warning(
      "SERVER_HOST=%s is not a loopback address. OpenCircle has no authentication; "
      "only expose it to a trusted network or put a reverse proxy with auth in front.",
      config.server.host,
    )

  uvicorn.run(
      "src.main:app",
      host=config.server.host,
      port=config.server.port,
      reload=config.server.reload,
  )


if __name__ == "__main__":
  main()