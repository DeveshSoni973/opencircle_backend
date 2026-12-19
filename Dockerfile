FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir uv
WORKDIR /app

# Build context is the parent opencircle folder so the sibling module is available
COPY opencircle_module /app/opencircle_module
COPY opencircle_backend /app/opencircle_backend

WORKDIR /app/opencircle_backend
RUN uv sync --no-dev

ENV SERVER_HOST=0.0.0.0 \
    SERVER_PORT=8000 \
    RELOAD=false
EXPOSE 8000

CMD ["uv", "run", "dev"]
