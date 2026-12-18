#!/usr/bin/env python3
"""Vietnam NAPAS 247 VietQR EMVCo TLV builder and CRC-16/CCITT-FALSE verifier."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

NAPAS_GUID = "A000000727"

BANK_BINS: dict[str, tuple[str, str]] = {
    "VCB": ("970436", "Vietcombank"),
    "TCB": ("970407", "Techcombank"),
    "MBB": ("970422", "MB Bank"),
    "ACB": ("970416", "ACB"),
    "BIDV": ("970418", "BIDV"),
    "CTG": ("970415", "VietinBank"),
    "VPB": ("970432", "VPBank"),
    "TPB": ("970423", "TPBank"),
    "VIB": ("970441", "VIB"),
    "STB": ("970403", "Sacombank"),
    "HDB": ("970437", "HDBank"),
    "SHB": ("970443", "SHB"),
    "MSB": ("970426", "MSB"),
    "OCB": ("970448", "OCB"),
    "EIB": ("970431", "Eximbank"),
    "LPB": ("970449", "LPBank"),
    "SCB": ("970429", "SCB"),
    "ABB": ("970425", "ABBank"),
    "NAB": ("970428", "Nam A Bank"),
    "BAB": ("970409", "Bac A Bank"),
}

BIN_TO_CODE: dict[str, str] = {bin_code: code for code, (bin_code, _) in BANK_BINS.items()}


def crc16_ccitt_false(data: bytes) -> str:
    """Compute CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) as 4-char uppercase hex."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return f"{crc:04X}"


def format_tlv(tag: str, value: str) -> str:
    """Format an EMVCo TLV data object using UTF-8 byte length."""
    if len(tag) != 2 or not tag.isdigit():
        raise ValueError(f"Invalid TLV tag: {tag!r}")
    encoded_len = len(value.encode("utf-8"))
    if encoded_len > 99:
        raise ValueError(f"TLV value for tag {tag} exceeds 99 bytes: {encoded_len}")
    return f"{tag}{encoded_len:02d}{value}"


def parse_tlv(payload: str) -> list[tuple[str, str]]:
    """Parse an EMVCo TLV string into a list of (tag, value) pairs."""
    items: list[tuple[str, str]] = []
    raw = payload.encode("utf-8")
    idx = 0
    total = len(raw)
    while idx < total:
        if idx + 4 > total:
            raise ValueError(f"Truncated TLV header at byte offset {idx}")
        tag = raw[idx : idx + 2].decode("ascii")
        length_str = raw[idx + 2 : idx + 4].decode("ascii")
        if not tag.isdigit() or not length_str.isdigit():
            raise ValueError(f"Non-numeric TLV tag/length at offset {idx}: {tag}{length_str}")
        length = int(length_str)
        val_start = idx + 4
        val_end = val_start + length
        if val_end > total:
            raise ValueError(
                f"TLV tag {tag} declares length {length}, exceeding remaining bytes ({total - val_start})"
            )
        value = raw[val_start:val_end].decode("utf-8")
        items.append((tag, value))
        idx = val_end
    return items


def resolve_bank_bin(bank_code: str | None, bank_bin: str | None) -> str:
    """Resolve a 6-digit NAPAS bank BIN from bank_bin or bank_code."""
    if bank_bin:
        cleaned = bank_bin.strip()
        if len(cleaned) != 6 or not cleaned.isdigit():
            raise ValueError(f"bankBin must be 6 digits, got {bank_bin!r}")
        return cleaned
    if bank_code:
        code = bank_code.strip().upper()
        if code in BANK_BINS:
            return BANK_BINS[code][0]
        raise ValueError(f"Unknown bankCode: {bank_code!r}")
    raise ValueError("Either bankBin or bankCode must be provided")


def build_vietqr(config: dict[str, Any]) -> str:
    """Build a complete NAPAS 247 VietQR EMVCo string with CRC-16 checksum."""
    qr_type_raw = str(config.get("qrType", "dynamic")).strip().lower()
    if qr_type_raw in ("static", "11"):
        initiation_method = "11"
    elif qr_type_raw in ("dynamic", "12"):
        initiation_method = "12"
    else:
        raise ValueError(f"Invalid qrType: {qr_type_raw!r} (expected 'static'/'11' or 'dynamic'/'12')")

    bank_bin = resolve_bank_bin(config.get("bankCode"), config.get("bankBin"))
    account_number = str(config.get("accountNumber", "")).strip()
    if not account_number or len(account_number) > 19:
        raise ValueError("accountNumber must be 1 to 19 characters")

    service_code = str(config.get("serviceCode", "QRIBFTTA")).strip().upper()
    if service_code not in ("QRIBFTTA", "QRIBFTTC", "QRPUSH"):
        raise ValueError(f"Unsupported serviceCode: {service_code!r}")

    currency = str(config.get("currency", "704")).strip()
    country_code = str(config.get("countryCode", "VN")).strip().upper()

    # Tag 38: Merchant Account Information (NAPAS 247)
    beneficiary_tlv = format_tlv("00", bank_bin) + format_tlv("01", account_number)
    tag38_value = (
        format_tlv("00", NAPAS_GUID)
        + format_tlv("01", beneficiary_tlv)
        + format_tlv("02", service_code)
    )

    parts = [
        format_tlv("00", "01"),
        format_tlv("01", initiation_method),
        format_tlv("38", tag38_value),
    ]

    if config.get("merchantCategoryCode"):
        parts.append(format_tlv("52", str(config["merchantCategoryCode"]).strip()))

    parts.append(format_tlv("53", currency))

    amount = config.get("amount")
    if amount is not None and str(amount).strip() != "":
        if isinstance(amount, float) and amount.is_integer():
            amount_str = str(int(amount))
        else:
            amount_str = str(amount).strip()
        parts.append(format_tlv("54", amount_str))

    parts.append(format_tlv("58", country_code))

    if config.get("merchantName"):
        parts.append(format_tlv("59", str(config["merchantName"]).strip()[:25]))
    if config.get("merchantCity"):
        parts.append(format_tlv("60", str(config["merchantCity"]).strip()[:15]))

    # Tag 62: Additional Data Field Template
    tag62_sub = []
    if config.get("billNumber"):
        tag62_sub.append(format_tlv("01", str(config["billNumber"]).strip()))
    if config.get("referenceLabel"):
        tag62_sub.append(format_tlv("05", str(config["referenceLabel"]).strip()))
    if config.get("terminalLabel"):
        tag62_sub.append(format_tlv("07", str(config["terminalLabel"]).strip()))
    if config.get("purpose"):
        tag62_sub.append(format_tlv("08", str(config["purpose"]).strip()))

    if tag62_sub:
        parts.append(format_tlv("62", "".join(tag62_sub)))

    body_without_crc = "".join(parts) + "6304"
    checksum = crc16_ccitt_false(body_without_crc.encode("utf-8"))
    return body_without_crc + checksum


def verify_vietqr(payload: str) -> dict[str, Any]:
    """Verify TLV structure, NAPAS 247 fields, and CRC-16/CCITT-FALSE checksum."""
    errors: list[str] = []
    cleaned = payload.strip()
    if len(cleaned) < 12:
        return {"valid": False, "errors": ["Payload too short"], "fields": {}}

    try:
        top_tags = parse_tlv(cleaned)
    except ValueError as exc:
        return {"valid": False, "errors": [f"TLV parse error: {exc}"], "fields": {}}

    tag_map = dict(top_tags)
    if top_tags[-1][0] != "63" or len(top_tags[-1][1]) != 4:
        errors.append("Tag 63 (CRC-16) must be the final 4-character tag")

    if tag_map.get("00") != "01":
        errors.append(f"Tag 00 must be '01', got {tag_map.get('00')!r}")
    if tag_map.get("01") not in ("11", "12"):
        errors.append(f"Tag 01 must be '11' or '12', got {tag_map.get('01')!r}")
    if tag_map.get("53") != "704":
        errors.append(f"Tag 53 (Currency) expected '704' (VND), got {tag_map.get('53')!r}")
    if tag_map.get("58") != "VN":
        errors.append(f"Tag 58 (Country) expected 'VN', got {tag_map.get('58')!r}")

    napas_info: dict[str, str] = {}
    if "38" not in tag_map:
        errors.append("Missing mandatory Tag 38 (NAPAS 247 Merchant Account Information)")
    else:
        try:
            sub38 = dict(parse_tlv(tag_map["38"]))
            if sub38.get("00") != NAPAS_GUID:
                errors.append(f"Tag 38.00 GUID expected {NAPAS_GUID!r}, got {sub38.get('00')!r}")
            if "01" in sub38:
                beneficiary = dict(parse_tlv(sub38["01"]))
                bank_bin = beneficiary.get("00", "")
                account = beneficiary.get("01", "")
                if len(bank_bin) != 6 or not bank_bin.isdigit():
                    errors.append(f"Invalid 6-digit NAPAS BIN in Tag 38.01.00: {bank_bin!r}")
                if not account:
                    errors.append("Missing account number in Tag 38.01.01")
                napas_info["bankBin"] = bank_bin
                napas_info["bankCode"] = BIN_TO_CODE.get(bank_bin, "UNKNOWN")
                napas_info["accountNumber"] = account
            else:
                errors.append("Missing Tag 38.01 (Beneficiary bank/account)")
            if "02" in sub38:
                napas_info["serviceCode"] = sub38["02"]
        except ValueError as exc:
            errors.append(f"Tag 38 nested TLV error: {exc}")

    additional: dict[str, str] = {}
    if "62" in tag_map:
        try:
            sub62 = dict(parse_tlv(tag_map["62"]))
            if "01" in sub62:
                additional["billNumber"] = sub62["01"]
            if "08" in sub62:
                additional["purpose"] = sub62["08"]
        except ValueError as exc:
            errors.append(f"Tag 62 nested TLV error: {exc}")

    provided_crc = tag_map.get("63", "").upper()
    expected_crc = crc16_ccitt_false(cleaned[:-4].encode("utf-8")) if len(cleaned) >= 4 else ""
    crc_valid = provided_crc == expected_crc
    if not crc_valid:
        errors.append(f"CRC-16 mismatch: provided {provided_crc!r}, expected {expected_crc!r}")

    return {
        "valid": len(errors) == 0,
        "crcValid": crc_valid,
        "providedCrc": provided_crc,
        "expectedCrc": expected_crc,
        "qrType": "static" if tag_map.get("01") == "11" else "dynamic" if tag_map.get("01") == "12" else None,
        "amount": tag_map.get("54"),
        "currency": tag_map.get("53"),
        "countryCode": tag_map.get("58"),
        "merchantName": tag_map.get("59"),
        "merchantCity": tag_map.get("60"),
        "napas": napas_info,
        "additional": additional,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and verify Vietnam NAPAS 247 VietQR EMVCo payloads with CRC-16/CCITT-FALSE."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    gen_p = sub.add_parser("generate", help="Generate a VietQR string from a JSON file.")
    gen_p.add_argument("--input", required=True, help="Path to VietQR JSON config.")
    gen_p.add_argument("--verify", action="store_true", help="Immediately verify generated payload.")
    gen_p.add_argument("--json", action="store_true", help="Output result as JSON.")

    ver_p = sub.add_parser("verify", help="Verify a VietQR EMVCo payload string.")
    ver_p.add_argument("payload", help="VietQR string to verify.")

    sub.add_parser("banks", help="List supported 6-digit NAPAS bank BINs.")

    args = parser.parse_args(argv)

    if args.command == "banks":
        for code, (bin_code, name) in sorted(BANK_BINS.items()):
            print(f"{code:6s} {bin_code}  {name}")
        return 0

    if args.command == "generate":
        config = json.loads(Path(args.input).read_text(encoding="utf-8"))
        payload = build_vietqr(config)
        verification = verify_vietqr(payload) if args.verify else None
        if args.json:
            out: dict[str, Any] = {"payload": payload}
            if verification is not None:
                out["verification"] = verification
            print(json.dumps(out, indent=2, ensure_ascii=False))
        else:
            print(payload)
            if verification is not None:
                print(f"CRC-16 valid: {verification['crcValid']} ({verification['expectedCrc']})")
        return 0 if (verification is None or verification["valid"]) else 1

    if args.command == "verify":
        result = verify_vietqr(args.payload)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result["valid"] else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
