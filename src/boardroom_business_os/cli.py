"""Command-line entry point."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import uvicorn

from .database import database_path, initialize
from .backup import create_backup, restore_backup


def _decode_csv_value(value: str | None):
    if value is None or not value.strip():
        return None
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def load_accountant_csv(file_path: Path, baseline_path: Path | None = None) -> dict:
    """Rebuild a reviewed package using the immutable JSON baseline plus CSV review columns."""
    repo_root = Path(__file__).resolve().parents[2]
    canonical_path = baseline_path or repo_root / "config" / "peru-tax-baseline-2026-review.json"
    try:
        package = json.loads(canonical_path.read_text(encoding="utf-8"))
        csv_text = file_path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise SystemExit(f"No se pudo leer el CSV o el paquete base: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit(f"El JSON base no es válido: {exc}") from exc

    lines = csv_text.splitlines()
    try:
        dialect = csv.Sniffer().sniff(csv_text[:4096], delimiters=",;\\t")
        reader = csv.DictReader(lines, dialect=dialect)
    except csv.Error:
        delimiter = ";" if lines[0].count(";") > lines[0].count(",") else ","
        reader = csv.DictReader(lines, delimiter=delimiter)
    if not reader.fieldnames or "parameter_id" not in reader.fieldnames:
        raise SystemExit("El CSV debe contener la columna parameter_id; no cambies los encabezados.")

    rules_by_id = {item["parameter_id"]: item for item in package.get("rules", [])}
    seen: set[str] = set()
    company_fields = {
        "company_ruc": "ruc",
        "company_tax_regime": "legal_tax_regime_2026",
        "service_exporter_registration": "registered_service_exporter",
        "company_ciiu": "ciiu_main_activity",
        "exchange_rate_policy": "accounting_policy_exchange_rate",
    }
    package_fields = {
        "package_accountant_name": "reviewer",
        "package_review_date": "reviewed_on",
        "package_overall_decision": "decision",
        "package_overall_comments": "overall_comments",
        "company_regime_confirmed": "company_regime_confirmed",
        "company_exporter_registration_confirmed": "company_exporter_registration_confirmed",
    }

    for row_number, row in enumerate(reader, start=2):
        parameter_id = (row.get("parameter_id") or "").strip()
        if not parameter_id:
            continue
        if parameter_id not in rules_by_id:
            raise SystemExit(f"Fila {row_number}: parameter_id desconocido: {parameter_id}")
        if parameter_id in seen:
            raise SystemExit(f"Fila {row_number}: parameter_id duplicado: {parameter_id}")
        seen.add(parameter_id)
        rule = rules_by_id[parameter_id]
        review = rule.setdefault("accountant_review", {})
        review["decision"] = (row.get("accountant_decision") or "pending").strip() or "pending"
        review["corrected_value"] = _decode_csv_value(row.get("corrected_value"))
        review["corrected_applicability"] = row.get("corrected_applicability") or ""
        review["comments"] = row.get("accountant_comments") or ""
        review["reviewer"] = row.get("accountant_name") or ""
        review["review_date"] = row.get("review_date") or ""
        review["replacement_source_url"] = row.get("replacement_source_url") or ""

        profile = package.setdefault("company_profile_to_complete", {})
        for csv_field, package_key in company_fields.items():
            value = (row.get(csv_field) or "").strip()
            if value:
                profile[package_key] = value

        package_review = package.setdefault("package_review", {})
        for csv_field, package_key in package_fields.items():
            value = (row.get(csv_field) or "").strip()
            if value:
                package_review[package_key] = value

    missing = sorted(set(rules_by_id) - seen)
    if missing:
        raise SystemExit("El CSV está incompleto; faltan parameter_id: " + ", ".join(missing))
    return package


def import_accountant_review(
    file_path: Path,
    api_url: str,
    imported_by: str,
    baseline_path: Path | None = None,
) -> None:
    """Submit a reviewed JSON or CSV tax baseline to the local feedback importer."""
    try:
        if file_path.suffix.lower() == ".csv":
            package = load_accountant_csv(file_path, baseline_path)
        elif file_path.suffix.lower() == ".json":
            package = json.loads(file_path.read_text(encoding="utf-8"))
        else:
            raise SystemExit("Formato no soportado. Usa .json o .csv.")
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

    backup = subparsers.add_parser("backup", help="Create a verified database + document-vault backup")
    backup.add_argument("file", type=Path, help="Destination .zip archive")

    restore = subparsers.add_parser("restore", help="Verify and restore a backup into a separate directory")
    restore.add_argument("file", type=Path, help="Source .zip archive")
    restore.add_argument("--target-dir", required=True, type=Path, help="New or empty destination directory")

    accountant = subparsers.add_parser(
        "import-accountant-review",
        help="Import an accountant-reviewed JSON or CSV tax baseline (does not activate rules)",
    )
    accountant.add_argument("file", type=Path, help="Returned accountant-reviewed .json or .csv")
    accountant.add_argument("--baseline", type=Path, help="Canonical baseline JSON (needed only if not in the repository)")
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
    elif args.command == "backup":
        result = create_backup(args.file)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.command == "restore":
        result = restore_backup(args.file, args.target_dir)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.command == "import-accountant-review":
        import_accountant_review(args.file, args.api_url, args.imported_by, args.baseline)


if __name__ == "__main__":
    main()
