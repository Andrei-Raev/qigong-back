"""ASGI entrypoint."""

import uvicorn

from qigong_back.application.app import create_app
from qigong_back.infra.config import get_settings

app = create_app()


def run() -> None:
    """Run the application with Uvicorn."""
    settings = get_settings()
    uvicorn.run(
        "qigong_back.main:app",
        host=settings.server.host,
        port=settings.server.port,
        log_config=None,
    )


if __name__ == "__main__":
    run()
