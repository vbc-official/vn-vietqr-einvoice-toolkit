# VietQR EMVCo & NAPAS 247 Specification Reference

This reference summarizes the EMVCo Merchant-Presented QR Code structure used by NAPAS 247 VietQR in Vietnam.

## 1. TLV Encoding Format

Every data object is encoded as `ID` (2 ASCII digits) + `Length` (2 ASCII digits, zero-padded, byte/character length of `Value`) + `Value` (UTF-8 / ASCII string).

Example:
- Tag `00`, Length `02`, Value `01` -> `000201`
- Tag `01`, Length `02`, Value `12` -> `010212`

## 2. Top-Level EMVCo / VietQR Tags

| Tag | Name | Format / Value | Notes |
| --- | --- | --- | --- |
| `00` | Payload Format Indicator | `"01"` | Mandatory, always `"01"` |
| `01` | Point of Initiation Method | `"11"` (static) or `"12"` (dynamic) | `"11"` reusable, `"12"` one-time/with invoice |
| `38` | Merchant Account Information (NAPAS) | Nested TLV | NAPAS 247 VietQR GUID `A000000727` |
| `52` | Merchant Category Code | 4 digits (default `"0000"`) | Optional if omitted, included when needed |
| `53` | Transaction Currency | `"704"` | ISO 4217 numeric code for VND |
| `54` | Transaction Amount | Numeric string (e.g. `"13000000"`) | Required for dynamic QR, optional for static |
| `58` | Country Code | `"VN"` | ISO 3166-1 alpha-2 |
| `59` | Merchant Name | Up to 25 chars | Optional in minimal VietQR, recommended |
| `60` | Merchant City | Up to 15 chars | Optional in minimal VietQR |
| `62` | Additional Data Field Template | Nested TLV | Bill number (`01`), purpose (`08`), etc. |
| `63` | CRC-16/CCITT-FALSE | 4 uppercase hex chars | Always last tag: `6304XXXX` |

## 3. Tag 38 (NAPAS 247 Merchant Account Information)

Tag `38` contains nested TLVs:
- `00`: Globally Unique Identifier = `"A000000727"` (NAPAS)
- `01`: Payment Network Specific (nested TLV):
  - `00`: Acquirer / Beneficiary Bank BIN (6 digits, e.g. `970436` for Vietcombank)
  - `01`: Beneficiary Account Number or Card Number (up to 19 chars)
- `02`: Service Code:
  - `"QRIBFTTA"`: Transfer to Bank Account (Interbank Fund Transfer)
  - `"QRIBFTTC"`: Transfer to Card
  - `"QRPUSH"`: Merchant Payment

## 4. Tag 62 (Additional Data Field Template)

Common sub-tags inside Tag `62`:
- `01`: Bill Number / Invoice Reference (e.g. `1C26TAA-00000001`)
- `05`: Reference Label
- `07`: Terminal Label
- `08`: Purpose of Transaction / Payment Description (e.g. `TT HD 1C26TAA 00000001`)

## 5. Major Vietnam Bank NAPAS BINs (6-digit)

| Code | Bank Name | NAPAS BIN |
| --- | --- | --- |
| `VCB` | Vietcombank | `970436` |
| `TCB` | Techcombank | `970407` |
| `MBB` | MB Bank | `970422` |
| `ACB` | ACB | `970416` |
| `BIDV` | BIDV | `970418` |
| `CTG` | VietinBank | `970415` |
| `VPB` | VPBank | `970432` |
| `TPB` | TPBank | `970423` |
| `VIB` | VIB | `970441` |
| `STB` | Sacombank | `970403` |
| `HDB` | HDBank | `970437` |
| `SHB` | SHB | `970443` |
| `MSB` | MSB | `970426` |
| `OCB` | OCB | `970448` |
| `EIB` | Eximbank | `970431` |
| `LPB` | LPBank | `970449` |

## 6. CRC-16/CCITT-FALSE Algorithm

- Polynomial: `0x1021`
- Initial value: `0xFFFF`
- Input: UTF-8 bytes of the entire payload up to and including `"6304"` (before the 4-char checksum)
- Output: 4-character uppercase hexadecimal string (`0000` to `FFFF`), no reflection, `xorOut = 0x0000`.

Reference check vector: `"123456789"` -> `0x29B1`.
