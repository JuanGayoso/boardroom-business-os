"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import uvicorn

from .database import database_path, initialize


def import_accountant_review(file_path: Path, api_url: str, imported_by: str) -> None:
    """Submit an accountant-reviewed JSON package to the local review importer."""
    try:
        package = json.loads(file_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SystemExit(f"No se pudo leer el archivo: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit(f"El archivo JSON no es válido: {exc}") from exc

    payload = json.dumps({"imported_by": imported_by, "package": package}).encode("utf-8")
    request = Request(
        f"{api_url.rstrip('/')}/tax-review/import",
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"El API rechazó el paquete ({exc.code}): {body}") from exc
    except URLError as exc:
        raise SystemExit(f"No se pudo conectar con BBOS en {api_url}: {exc.reason}") from exc
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(prog="bbos", description="BoardRoom Business OS")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init-db", help="Create the local SQLite schema")

    serve = subparsers.add_parser("serve", help="Run the local API")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", default=8000, type=int)

    accountant = subparsers.add_parser(
        "import-accountant-review",
        help="Import a JSON tax baseline reviewed by the accountant (does not activate rules)",
    )
    accountant.add_argument("file", type=Path, help="Path to the returned accountant-reviewed JSON")
    accountant.add_argument("--api-url", default="http://127.0.0.1:8000")
    accountant.add_argument("--imported-by", required=True, help="Name of the person importing the package")

    args = parser.parse_args()

    if args.command == "init-db":
        initialize()
        print(f"Base SQLite inicializada en: {database_path()}")
    elif args.command == "serve":
        if args.host not in ("127.0.0.1", "localhost", "::1"):
            parser.error("Por seguridad, la primera versión solo permite escuchar en localhost.")
        uvicorn.run("boardroom_business_os.api:app", host=args.host, port=args.port, reload=False)
    elif args.command == "import-accountant-review":
        import_accountant_review(args.file, args.api_url, args.imported_by)


if __name__ == "__main__":
    main()
