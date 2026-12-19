from uuid import uuid4
from sqlmodel import Session, select
from src.db.db_connection import engine
from src.db.provider_models import ProviderModel
from src.db.providers import ProviderKey

# Edit this list directly to update default models seeded into SQLite.
DEFAULT_PROVIDER_MODELS: dict[ProviderKey, list[str]] = {
    ProviderKey.OPENAI: ["gpt-6.3-astra", "gpt-6.2-sol", "gpt-6.1-terra", "gpt-6-luna"],
    ProviderKey.ANTHROPIC: ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5", "claude-fable-5-2"],
    ProviderKey.GOOGLE: ["gemini-4-carbon", "gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.1-pro-preview"],
    ProviderKey.GROQ: ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"],
    ProviderKey.OPENROUTER: ["anthropic/claude-sonnet-5-5", "openai/gpt-6.3-astra", "google/gemini-4-hydrogen"],
    ProviderKey.NVIDIA: ["meta/llama-3.3-70b-instruct", "deepseek-ai/deepseek-r1", "deepseek-ai/deepseek-v3"],
}


def seed_provider_models() -> None:
    with Session(engine) as session:
        existing = {
            (row.provider_key, row.model_id)
            for row in session.exec(select(ProviderModel)).all()
        }
        added = 0
        for provider_key, model_ids in DEFAULT_PROVIDER_MODELS.items():
            for model_id in model_ids:
                if (provider_key, model_id) not in existing:
                    session.add(
                        ProviderModel(
                            id=str(uuid4()),
                            provider_key=provider_key,
                            model_id=model_id,
                        )
                    )
                    added += 1
        if added:
            session.commit()
