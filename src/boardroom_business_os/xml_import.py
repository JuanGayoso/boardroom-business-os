"""Conservative parser for common UBL invoice/credit/debit note structures.

Parsing extracts candidate values only. It never approves a document or determines tax treatment.
"""

from __future__ import annotations

import hashlib
from typing import Any

from defusedxml import ElementTree


SUPPORTED_ROOTS = {
    "Invoice": "invoice",
    "CreditNote": "credit_note",
    "DebitNote": "debit_note",
}


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def direct_text(element: Any, name: str) -> str | None:
    for child in list(element):
        if local_name(child.tag) == name and child.text:
            return child.text.strip()
    return None


def descendant_text(element: Any, name: str) -> str | None:
    for node in element.iter():
        if local_name(node.tag) == name and node.text and node.text.strip():
            return node.text.strip()
    return None


def parse_ubl_document(xml_text: str) -> dict[str, Any]:
    """Parse a supported UBL root into a review-required normalized draft."""
    if not xml_text or not xml_text.strip():
        raise ValueError("El XML está vacío.")
    root = ElementTree.fromstring(xml_text)
    root_name = local_name(root.tag)
    if root_name not in SUPPORTED_ROOTS:
        raise ValueError(f"Tipo de documento UBL no soportado: {root_name}")

    supplier = next((n for n in root.iter() if local_name(n.tag) == "AccountingSupplierParty"), None)
    customer = next((n for n in root.iter() if local_name(n.tag) == "AccountingCustomerParty"), None)
    if supplier is None or customer is None:
        raise ValueError("El XML no contiene proveedor y cliente en el perfil esperado.")

    total = descendant_text(root, "PayableAmount")
    if total is None:
        raise ValueError("El XML no contiene PayableAmount.")

    return {
        "document_type": SUPPORTED_ROOTS[root_name],
        "document_number": direct_text(root, "ID"),
        "issue_date": direct_text(root, "IssueDate"),
        "due_date": direct_text(root, "DueDate"),
        "currency": direct_text(root, "DocumentCurrencyCode") or "PEN",
        "issuer_tax_id": descendant_text(supplier, "CompanyID"),
        "receiver_tax_id": descendant_text(customer, "CompanyID"),
        "taxable_base": descendant_text(root, "TaxExclusiveAmount"),
        "igv_amount": descendant_text(root, "TaxAmount"),
        "total_amount": total,
        "source_file_sha256": hashlib.sha256(xml_text.encode("utf-8")).hexdigest(),
        "parser_name": "bbos-ubl-basic",
        "parser_version": "0.1.0",
        "import_state": "needs_review",
        "requires_human_review": True,
        "limitations": [
            "Perfil UBL básico: verificar contra el XML original y el tipo de comprobante.",
            "No valida firma digital ni determina tratamiento tributario.",
            "No genera asiento contable ni registra una cuenta por cobrar/pagar.",
        ],
    }
