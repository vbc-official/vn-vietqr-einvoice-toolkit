---
name: vn-vietqr-einvoice-toolkit
description: Generates and verifies Vietnam NAPAS 247 VietQR EMVCo TLV payloads (CRC-16/CCITT-FALSE) and validates Vietnam E-Invoice XML/JSON files under ND 123/2020/ND-CP and TT 78/2021/TT-BTC. Use when working with VietQR bank transfers, EMVCo Tag 38/62/63 checksums, Vietnam VAT invoice XML validation, or invoice-to-QR payment reconciliation.
---

# Vietnam VietQR & E-Invoice Toolkit

Zero-dependency toolkit for generating/verifying Vietnam NAPAS 247 VietQR EMVCo payloads and validating Vietnam electronic invoices (ND 123/2020/ND-CP & TT 78/2021/TT-BTC).

## Capabilities

1. **VietQR EMVCo & CRC-16/CCITT-FALSE (`scripts/vietqr_crc.py`, `scripts/vietqr_builder.ts`)**:
   - Builds static (`11`) and dynamic (`12`) VietQR payloads with NAPAS 247 GUID (`A000000727`), 6-digit bank BIN lookup (VCB, TCB, MBB, ACB, BIDV, CTG, VPB, TPB, etc.), account number, VND currency (`704`), country (`VN`), and Tag 62 bill/purpose fields.
   - Computes and verifies CRC-16/CCITT-FALSE (`0x1021`, init `0xFFFF`) and validates TLV structure.

2. **Vietnam E-Invoice Validator (`scripts/einvoice_validator.py`)**:
   - Parses XML (`HDon`/`DLHDon`) and JSON invoices.
   - Checks 10-digit or 13-digit tax codes (`MST`), invoice form & serial symbols (`KHMSHDon`, `KHHDon`), issue date (`NLap`), VAT rates (`0%`, `5%`, `8%`, `10%`, `KCT`, `KKKNT`), line-item math, totals reconciliation (`TgTCThue`, `TgTThue`, `TgTTTBSo`), and XMLDSig digital signature presence (`DSCKS`).

3. **Invoice-to-VietQR Reconciliation (`scripts/invoice_reconcile.js`)**:
   - Cross-checks e-invoice seller bank account (`STKNHang`), currency (`VND`), and grand total (`TgTTTBSo`) against a VietQR payload.

## Quick Commands

```bash
# Generate and verify VietQR from sample JSON (Python)
python scripts/vietqr_crc.py generate --input templates/sample-vietqr.json --verify --json

# Validate sample E-Invoice XML (Python)
python scripts/einvoice_validator.py templates/sample-einvoice.xml

# Generate and verify VietQR (Node 26 TypeScript)
node scripts/vietqr_builder.ts --input templates/sample-vietqr.json

# Reconcile E-Invoice and VietQR (Node.js)
node scripts/invoice_reconcile.js --invoice templates/sample-einvoice.xml
```

## References

- [references/vietqr-emvco-spec.md](references/vietqr-emvco-spec.md)
- [references/einvoice-nd123-tt78-schema.md](references/einvoice-nd123-tt78-schema.md)
