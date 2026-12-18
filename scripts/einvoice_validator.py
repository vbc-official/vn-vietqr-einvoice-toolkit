#!/usr/bin/env python3
"""Vietnam E-Invoice XML/JSON validator for ND 123/2020/ND-CP and TT 78/2021/TT-BTC."""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

MST_RE = re.compile(r"^(?:\d{10}|\d{10}-\d{3}|\d{13})$")
KHMS_RE = re.compile(r"^[1-6]$")
KHH_RE = re.compile(r"^[CK]\d{2}[TDLMNBG][A-Z]{2}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

VAT_RATES: dict[str, Decimal | None] = {
    "0%": Decimal("0"),
    "5%": Decimal("0.05"),
    "8%": Decimal("0.08"),
    "10%": Decimal("0.10"),
    "KCT": None,
    "KKKNT": None,
}

TOLERANCE = Decimal("1")


def _to_decimal(val: Any) -> Decimal | None:
    if val is None:
        return None
    text = str(val).strip()
    if not text:
        return None
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def _parse_vat_rate(rate_str: str | None) -> tuple[bool, Decimal | None]:
    if not rate_str:
        return False, None
    cleaned = rate_str.strip().upper()
    if cleaned in VAT_RATES:
        return True, VAT_RATES[cleaned]
    if cleaned.startswith("KHAC:") and cleaned.endswith("%"):
        pct = _to_decimal(cleaned[5:-1])
        if pct is not None and Decimal("0") <= pct <= Decimal("100"):
            return True, pct / Decimal("100")
    return False, None


def _xml_text(parent: ET.Element | None, path: str) -> str | None:
    if parent is None:
        return None
    el = parent.find(path)
    if el is not None and el.text is not None:
        return el.text.strip()
    return None


def _extract_from_xml(xml_path: Path) -> dict[str, Any]:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    dl = root.find("DLHDon")
    if dl is None and root.tag == "DLHDon":
        dl = root

    tt_chung = dl.find("TTChung") if dl is not None else None
    nd = dl.find("NDHDon") if dl is not None else None
    nban = nd.find("NBan") if nd is not None else None
    nmua = nd.find("NMua") if nd is not None else None
    ttoan = nd.find("TToan") if nd is not None else None

    items: list[dict[str, Any]] = []
    dshhdvu = nd.find("DSHHDVu") if nd is not None else None
    if dshhdvu is not None:
        for item in dshhdvu.findall("HHDVu"):
            items.append(
                {
                    "STT": _xml_text(item, "STT"),
                    "TChat": _xml_text(item, "TChat") or "1",
                    "THHDVu": _xml_text(item, "THHDVu"),
                    "SLuong": _xml_text(item, "SLuong"),
                    "DGia": _xml_text(item, "DGia"),
                    "ThTien": _xml_text(item, "ThTien"),
                    "TSuat": _xml_text(item, "TSuat"),
                    "TThue": _xml_text(item, "TThue"),
                }
            )

    has_sig = False
    dscks = root.find("DSCKS")
    if dscks is not None:
        for el in dscks.iter():
            local = el.tag.split("}")[-1]
            if local == "SignatureValue" and (el.text or "").strip():
                has_sig = True
                break

    return {
        "KHMSHDon": _xml_text(tt_chung, "KHMSHDon"),
        "KHHDon": _xml_text(tt_chung, "KHHDon"),
        "SHDon": _xml_text(tt_chung, "SHDon"),
        "NLap": _xml_text(tt_chung, "NLap"),
        "DVTTe": _xml_text(tt_chung, "DVTTe") or "VND",
        "seller": {
            "Ten": _xml_text(nban, "Ten"),
            "MST": _xml_text(nban, "MST"),
            "STKNHang": _xml_text(nban, "STKNHang"),
        },
        "buyer": {
            "Ten": _xml_text(nmua, "Ten"),
            "MST": _xml_text(nmua, "MST"),
        },
        "items": items,
        "totals": {
            "TgTCThue": _xml_text(ttoan, "TgTCThue"),
            "TgTThue": _xml_text(ttoan, "TgTThue"),
            "TgTTTBSo": _xml_text(ttoan, "TgTTTBSo"),
        },
        "hasDigitalSignature": has_sig,
    }


def _extract_from_json(json_path: Path) -> dict[str, Any]:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    return {
        "KHMSHDon": str(data.get("KHMSHDon", "")).strip() or None,
        "KHHDon": str(data.get("KHHDon", "")).strip() or None,
        "SHDon": str(data.get("SHDon", "")).strip() or None,
        "NLap": str(data.get("NLap", "")).strip() or None,
        "DVTTe": str(data.get("DVTTe", "VND")).strip(),
        "seller": data.get("seller", {}),
        "buyer": data.get("buyer", {}),
        "items": data.get("items", []),
        "totals": data.get("totals", {}),
        "hasDigitalSignature": bool(data.get("hasDigitalSignature") or data.get("DSCKS")),
    }


def validate_einvoice(doc: dict[str, Any]) -> dict[str, Any]:
    """Validate normalized e-invoice fields against ND 123/2020 and TT 78/2021 rules."""
    errors: list[str] = []
    warnings: list[str] = []

    khms = doc.get("KHMSHDon") or ""
    khh = doc.get("KHHDon") or ""
    if not KHMS_RE.match(khms):
        errors.append(f"Invalid KHMSHDon {khms!r}: expected single digit 1-6")
    if not KHH_RE.match(khh):
        errors.append(f"Invalid KHHDon {khh!r}: expected format [CK][0-9]{{2}}[TDLMNBG][A-Z]{{2}} (e.g. C26TAA)")

    nlap = doc.get("NLap") or ""
    if not DATE_RE.match(nlap):
        errors.append(f"Invalid NLap issue date {nlap!r}: expected YYYY-MM-DD")

    seller_mst = str((doc.get("seller") or {}).get("MST") or "").strip()
    if not MST_RE.match(seller_mst):
        errors.append(f"Invalid seller MST {seller_mst!r}: expected 10 or 13 digits")

    buyer_mst = str((doc.get("buyer") or {}).get("MST") or "").strip()
    if buyer_mst and not MST_RE.match(buyer_mst):
        errors.append(f"Invalid buyer MST {buyer_mst!r}: expected 10 or 13 digits")

    items = doc.get("items") or []
    if not items:
        errors.append("Invoice must contain at least one line item (HHDVu)")

    sum_pre_tax = Decimal("0")
    sum_vat = Decimal("0")

    for idx, item in enumerate(items, start=1):
        label = f"Item #{idx}"
        qty = _to_decimal(item.get("SLuong"))
        price = _to_decimal(item.get("DGia"))
        line_amt = _to_decimal(item.get("ThTien"))
        line_vat = _to_decimal(item.get("TThue"))
        rate_str = item.get("TSuat")

        if line_amt is None:
            errors.append(f"{label}: missing or non-numeric ThTien")
            continue

        if qty is not None and price is not None:
            expected_amt = qty * price
            if abs(expected_amt - line_amt) > TOLERANCE:
                errors.append(
                    f"{label}: SLuong ({qty}) * DGia ({price}) = {expected_amt}, differs from ThTien ({line_amt})"
                )

        valid_rate, rate_dec = _parse_vat_rate(rate_str)
        if not valid_rate:
            errors.append(f"{label}: invalid VAT rate TSuat {rate_str!r}")
        elif rate_dec is not None and line_vat is not None:
            expected_vat = line_amt * rate_dec
            if abs(expected_vat - line_vat) > TOLERANCE:
                errors.append(
                    f"{label}: expected VAT {expected_vat} for rate {rate_str}, got TThue ({line_vat})"
                )

        sum_pre_tax += line_amt
        if line_vat is not None:
            sum_vat += line_vat
        elif rate_dec is not None:
            sum_vat += line_amt * rate_dec

    totals = doc.get("totals") or {}
    tg_cthue = _to_decimal(totals.get("TgTCThue"))
    tg_tthue = _to_decimal(totals.get("TgTThue"))
    tg_tttb = _to_decimal(totals.get("TgTTTBSo"))

    if tg_cthue is None or tg_tthue is None or tg_tttb is None:
        errors.append("Totals must include numeric TgTCThue, TgTThue, and TgTTTBSo")
    else:
        if abs(sum_pre_tax - tg_cthue) > TOLERANCE:
            errors.append(f"Total pre-tax mismatch: sum(ThTien)={sum_pre_tax}, TgTCThue={tg_cthue}")
        if abs(sum_vat - tg_tthue) > TOLERANCE:
            errors.append(f"Total VAT mismatch: sum(TThue)={sum_vat}, TgTThue={tg_tthue}")
        if abs((tg_cthue + tg_tthue) - tg_tttb) > TOLERANCE:
            errors.append(f"Grand total mismatch: TgTCThue + TgTThue = {tg_cthue + tg_tthue}, TgTTTBSo={tg_tttb}")

    has_sig = bool(doc.get("hasDigitalSignature"))
    if not has_sig:
        warnings.append("Digital signature (DSCKS) is missing; required before tax-authority issuance")

    return {
        "valid": len(errors) == 0,
        "invoiceSymbol": f"{khms}{khh}",
        "invoiceNumber": doc.get("SHDon"),
        "sellerMst": seller_mst,
        "grandTotal": str(tg_tttb) if tg_tttb is not None else None,
        "currency": doc.get("DVTTe"),
        "hasDigitalSignature": has_sig,
        "errors": errors,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate Vietnam e-invoice XML/JSON against ND 123/2020 & TT 78/2021."
    )
    parser.add_argument("input_file", help="Path to e-invoice XML or JSON file.")
    parser.add_argument("--require-signature", action="store_true", help="Fail if digital signature is absent.")
    args = parser.parse_args(argv)

    path = Path(args.input_file)
    if not path.is_file():
        print(json.dumps({"valid": False, "errors": [f"File not found: {path}"]}, indent=2))
        return 1

    try:
        if path.suffix.lower() == ".xml":
            doc = _extract_from_xml(path)
        else:
            doc = _extract_from_json(path)
    except Exception as exc:
        print(json.dumps({"valid": False, "errors": [f"Parse error: {exc}"]}, indent=2))
        return 1

    report = validate_einvoice(doc)
    if args.require_signature and not report["hasDigitalSignature"]:
        report["valid"] = False
        report["errors"].append("Digital signature required (--require-signature)")

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
