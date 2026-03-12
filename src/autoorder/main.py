"""Entry point for running the server."""

import uvicorn

from autoorder.config import settings


def main() -> None:
    uvicorn.run(
        "autoorder.api.app:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )


if __name__ == "__main__":
    main()
