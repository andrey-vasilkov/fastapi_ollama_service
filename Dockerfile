FROM python:3.10-slim

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN pip install --upgrade pip
RUN pip install uv
RUN uv sync --frozen --no-dev --no-install-project

COPY main.py provider.py models.py config_file.py ./

ENV OLLAMA_BASE_URL=http://host.docker.internal:11434/v1

EXPOSE 8000

CMD ["uv", "run", "--no-sync", "uvicorn", "main:app", "--host=0.0.0.0", "--port=8000"]


