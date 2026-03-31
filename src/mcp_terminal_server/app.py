from __future__ import annotations

import asyncio
import os
import platform
import shutil
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI
from mcp.server.fastmcp import FastMCP


APP_NAME = "docker-mcp-terminal"
DEFAULT_TIMEOUT = int(os.getenv("MCP_COMMAND_TIMEOUT", "30"))
MAX_OUTPUT_CHARS = int(os.getenv("MCP_MAX_OUTPUT_CHARS", "20000"))
WORKSPACE_ROOT = Path(os.getenv("MCP_WORKSPACE_ROOT", "/workspace")).resolve()
SKILLS_ASSETS_DIR = Path(os.getenv("SKILLS_ASSETS_DIR", "/opt/skills-assets")).resolve()


def _resolve_workspace_path(raw_cwd: str | None) -> Path:
    candidate = (WORKSPACE_ROOT / (raw_cwd or ".")).resolve()
    try:
        candidate.relative_to(WORKSPACE_ROOT)
    except ValueError as exc:
        raise ValueError("cwd must stay inside the configured workspace root") from exc
    return candidate


def _truncate_output(value: str) -> tuple[str, bool]:
    if len(value) <= MAX_OUTPUT_CHARS:
        return value, False
    clipped = value[:MAX_OUTPUT_CHARS]
    suffix = "\n...[truncated]..."
    return clipped + suffix, True


def _shell_command(shell: str, command: str) -> list[str]:
    normalized = shell.lower()
    if normalized == "bash":
        return ["bash", "-lc", command]
    if normalized == "sh":
        return ["sh", "-lc", command]
    if normalized == "powershell":
        return ["powershell", "-NoLogo", "-NoProfile", "-Command", command]
    if normalized == "cmd":
        return ["cmd", "/c", command]
    raise ValueError("Unsupported shell. Use one of: bash, sh, powershell, cmd.")


mcp = FastMCP(
    APP_NAME,
    instructions=(
        "A minimal MCP server running in Docker. "
        "It exposes exactly two tools: terminal and liveness_check."
    ),
)

WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)
SKILLS_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
root_sse_app = mcp.sse_app()
prefixed_sse_app = mcp.sse_app("/mcp")


@mcp.tool()
async def terminal(
    command: str,
    cwd: str = ".",
    timeout_seconds: int = DEFAULT_TIMEOUT,
    shell: str = "bash",
) -> dict:
    """Execute a terminal command inside the configured workspace root."""
    if not command.strip():
        raise ValueError("command must not be empty")
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be greater than 0")

    resolved_cwd = _resolve_workspace_path(cwd)
    resolved_cwd.mkdir(parents=True, exist_ok=True)

    process = await asyncio.create_subprocess_exec(
        *_shell_command(shell, command),
        cwd=str(resolved_cwd),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    timed_out = False
    try:
        stdout_bytes, stderr_bytes = await asyncio.wait_for(
            process.communicate(), timeout=timeout_seconds
        )
    except asyncio.TimeoutError:
        timed_out = True
        process.kill()
        stdout_bytes, stderr_bytes = await process.communicate()

    stdout_text, stdout_truncated = _truncate_output(
        stdout_bytes.decode("utf-8", errors="replace")
    )
    stderr_text, stderr_truncated = _truncate_output(
        stderr_bytes.decode("utf-8", errors="replace")
    )

    return {
        "command": command,
        "shell": shell,
        "cwd": str(resolved_cwd),
        "workspace_root": str(WORKSPACE_ROOT),
        "exit_code": process.returncode,
        "timed_out": timed_out,
        "stdout": stdout_text,
        "stderr": stderr_text,
        "stdout_truncated": stdout_truncated,
        "stderr_truncated": stderr_truncated,
        "timeout_seconds": timeout_seconds,
    }


@mcp.tool()
def liveness_check() -> dict:
    """Return basic liveness and runtime information for diagnostics."""
    return {
        "status": "ok",
        "service": APP_NAME,
        "utc_time": datetime.now(UTC).isoformat(),
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "workspace_root": str(WORKSPACE_ROOT),
        "skills_assets_dir": str(SKILLS_ASSETS_DIR),
        "bash_available": shutil.which("bash") is not None,
        "powershell_available": shutil.which("powershell") is not None,
    }


app = FastAPI(title=APP_NAME)


@app.get("/healthz")
def healthz() -> dict:
    return {
        "status": "ok",
        "service": APP_NAME,
        "utc_time": datetime.now(UTC).isoformat(),
    }


app.mount("/mcp", prefixed_sse_app)
app.mount("/", root_sse_app)
