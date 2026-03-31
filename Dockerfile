FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MCP_HOST=0.0.0.0 \
    MCP_PORT=8000 \
    MCP_WORKSPACE_ROOT=/workspace \
    MCP_COMMAND_TIMEOUT=30 \
    MCP_MAX_OUTPUT_CHARS=20000 \
    SKILLS_ASSETS_DIR=/opt/skills-assets

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY src ./src
COPY skills-assets /opt/skills-assets
COPY workspace /workspace

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=3).read()"

CMD ["uvicorn", "src.mcp_terminal_server.app:app", "--host", "0.0.0.0", "--port", "8000"]
