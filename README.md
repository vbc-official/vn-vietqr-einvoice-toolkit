# vn-vietqr-einvoice-toolkit

Zero-dependency toolkit for Vietnam **NAPAS 247 VietQR** (EMVCo TLV + CRC-16/CCITT-FALSE) generation/verification and **Vietnam E-Invoice** XML/JSON validation (Decree 123/2020/ND-CP & Circular 78/2021/TT-BTC).

## Features

- **VietQR EMVCo Builder & Verifier**:
  - Static (`11`) and Dynamic (`12`) QR codes.
  - Built-in 6-digit NAPAS BIN table for major Vietnamese banks (VCB, TCB, MBB, ACB, BIDV, CTG, VPB, TPB, VIB, STB, HDB, SHB, MSB, OCB, EIB, LPB).
  - Tag `38` (NAPAS `A000000727`), Tag `53` (`704` VND), Tag `58` (`VN`), Tag `62` (bill number and payment purpose), and Tag `63` (CRC-16/CCITT-FALSE, polynomial `0x1021`, init `0xFFFF`).
- **E-Invoice Validator (ND 123/2020 & TT 78/2021)**:
  - Validates 10-digit and 13-digit tax codes (`MST`).
  - Checks form and serial symbols (`KHMSHDon` and `KHHDon`, e.g., `1C26TAA`).
  - Verifies line-item arithmetic, VAT rates (`0%`, `5%`, `8%`, `10%`, `KCT`, `KKKNT`), totals reconciliation (`TgTCThue`, `TgTThue`, `TgTTTBSo`), and digital signature presence (`DSCKS`).
- **Invoice-to-VietQR Reconciliation**:
  - Confirms seller bank account, currency, and grand total match between an e-invoice and a VietQR payment string.
- **Zero External Dependencies**:
  - Runs on pure Python 3.12 stdlib, Node.js v26+, POSIX Bash, and Windows PowerShell.

## Repository Layout

- `scripts/vietqr_crc.py`: Python VietQR TLV builder and CRC-16 verifier.
- `scripts/einvoice_validator.py`: Python E-Invoice XML/JSON validator.
- `scripts/vietqr_builder.ts`: Node 26 TypeScript VietQR builder and verifier.
- `scripts/invoice_reconcile.js`: Node.js invoice-to-VietQR reconciliation CLI.
- `scripts/run_vietqr_einvoice.sh`: POSIX Bash pipeline runner.
- `scripts/Invoke-VietQrEinvoice.ps1`: Windows PowerShell pipeline runner.
- `templates/sample-vietqr.json`: Synthetic VietQR configuration template.
- `templates/sample-einvoice.xml`: Synthetic VAT e-invoice XML template.
- `references/vietqr-emvco-spec.md`: EMVCo / NAPAS 247 specification notes.
- `references/einvoice-nd123-tt78-schema.md`: ND 123/2020 & TT 78/2021 validation rules.

## Usage

### Python

```bash
python scripts/vietqr_crc.py generate --input templates/sample-vietqr.json --verify --json
python scripts/vietqr_crc.py banks
python scripts/einvoice_validator.py templates/sample-einvoice.xml
```

### Node.js (v26+)

```bash
node scripts/vietqr_builder.ts --input templates/sample-vietqr.json
node scripts/invoice_reconcile.js --invoice templates/sample-einvoice.xml
```

### Shell Runners

```bash
bash scripts/run_vietqr_einvoice.sh
```

```powershell
.\scripts\Invoke-VietQrEinvoice.ps1
```

## License

MIT License (c) 2026 VBC
