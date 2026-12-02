"""Command-line entry point."""

from __future__ import annotations

import argparse

import uvicorn

from .database import database_path, initialize


def main() -> None:
    parser = argparse.ArgumentParser(prog="bbos", description="BoardRoom Business OS")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init-db", help="Create the local SQLite schema")
    serve = subparsers.add_parser("serve", help="Run the local API")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", default=8000, type=int)
    args = parser.parse_args()

    if args.command == "init-db":
        initialize()
        print(f"Base SQLite inicializada en: {database_path()}")
    elif args.command == "serve":
        if args.host not in ("127.0.0.1", "localhost", "::1"):
            parser.error("Por seguridad, la primera versión solo permite escuchar en localhost.")
        uvicorn.run("boardroom_business_os.api:app", host=args.host, port=args.port, reload=False)


if __name__ == "__main__":
    main()
