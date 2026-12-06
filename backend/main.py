import os
import sys
from pathlib import Path
import uvicorn


def _ensure_stdio():
    """
    PyInstaller --noconsole sets sys.stdout and sys.stderr to None on Windows,
    which causes uvicorn's default logger/isatty checks to crash.
    Redirect them to a log file under %APPDATA%/Aegis (or devnull) before importing app.
    """
    if sys.stdout is not None and sys.stderr is not None:
        return
    try:
        appdata = os.environ.get("APPDATA") or str(Path.home())
        log_dir = Path(appdata) / "Aegis"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = open(log_dir / "backend.log", "a", encoding="utf-8", buffering=1)
    except Exception:
        log_file = open(os.devnull, "w", encoding="utf-8")

    if sys.stdout is None:
        sys.stdout = log_file
    if sys.stderr is None:
        sys.stderr = log_file


_ensure_stdio()

from app.api.app import create_app
from app.core.config import get_settings

app = create_app()


def start():
    """
    Entry point for the Aegis backend application.
    """
    settings = get_settings()
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        reload=False,
        use_colors=False,
    )


if __name__ == "__main__":
    start()
