"""
Dev-only pytest runner for local HTML test UI.
Enable with ENABLE_TEST_RUNNER_UI=true (never enable on public production).
"""
import os
import sys
import subprocess
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.config import settings

router = APIRouter()


class PytestRunRequest(BaseModel):
    pytest_args: list[str] = Field(
        default_factory=lambda: ["tests/test_chatbot_api.py", "-q", "--tb=short"],
        description="Arguments passed to pytest (no shell)",
    )


def _backend_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent.parent


def _python_for_pytest() -> str:
    """
    Prefer OS-appropriate venv interpreter. Linux/macOS containers must not use
    Windows .venv/Scripts/python.exe (wrong binary; can trigger WSL/socket errors).
    """
    root = _backend_root()
    if sys.platform == "win32":
        candidates = [
            root / ".venv" / "Scripts" / "python.exe",
            root / "venv" / "Scripts" / "python.exe",
            root / ".venv" / "bin" / "python",
            root / "venv" / "bin" / "python",
        ]
    else:
        candidates = [
            root / ".venv" / "bin" / "python",
            root / "venv" / "bin" / "python",
        ]
    for p in candidates:
        if p.is_file():
            return str(p)
    return sys.executable


def _validate_args(args: list[str]) -> None:
    if len(args) > 80:
        raise HTTPException(status_code=400, detail="Too many pytest arguments")
    for a in args:
        if not a or len(a) > 512:
            raise HTTPException(status_code=400, detail="Invalid argument length")
        if any(c in a for c in ";|&\n\r`$"):
            raise HTTPException(status_code=400, detail="Forbidden character in argument")
        if ".." in a:
            raise HTTPException(status_code=400, detail="'..' not allowed in arguments")


@router.get("/health")
async def pytest_runner_health():
    return {"enabled": True, "runner": "dev_pytest"}


@router.post("/run")
async def pytest_run(body: PytestRunRequest):
    if not settings.ENABLE_TEST_RUNNER_UI:
        raise HTTPException(status_code=404, detail="Test runner disabled")
    _validate_args(body.pytest_args)
    root = _backend_root()
    py = _python_for_pytest()
    cmd = [py, "-m", "pytest", *body.pytest_args]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=600,
            env={**os.environ, "PYTHONUNBUFFERED": "1"},
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="pytest timed out")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)[:500])
    return {
        "returncode": proc.returncode,
        "stdout": proc.stdout[-200000:],
        "stderr": proc.stderr[-200000:],
        "command": cmd,
    }
