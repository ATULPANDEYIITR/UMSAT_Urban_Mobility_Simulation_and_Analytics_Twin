"""Start the UMSAT HTTP API using environment-based configuration."""

from __future__ import annotations

import os

import uvicorn


def main() -> None:
    host = os.getenv("UMSAT_HOST", "127.0.0.1").strip()
    port_text = os.getenv("UMSAT_PORT", "8000").strip()
    log_level = os.getenv("UMSAT_LOG_LEVEL", "info").strip().lower()
    if not host:
        raise SystemExit("UMSAT_HOST must not be empty")
    try:
        port = int(port_text)
    except ValueError as exc:
        raise SystemExit("UMSAT_PORT must be an integer") from exc
    if not 1 <= port <= 65535:
        raise SystemExit("UMSAT_PORT must be between 1 and 65535")
    if log_level not in {"critical", "error", "warning", "info", "debug", "trace"}:
        raise SystemExit("UMSAT_LOG_LEVEL must be a valid Uvicorn log level")
    uvicorn.run("umsat.api:app", host=host, port=port, log_level=log_level)


if __name__ == "__main__":
    main()
