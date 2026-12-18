# Vietnam E-Invoice Schema Reference (ND 123/2020/ND-CP & TT 78/2021/TT-BTC)

This reference summarizes the structural and arithmetic validation rules for Vietnam electronic invoices under Decree 123/2020/ND-CP and Circular 78/2021/TT-BTC.

## 1. Tax Code (Ma so thue - MST)

- Standard enterprise MST: 10 digits (`^\d{10}$`), e.g. `0100000000`.
- Branch / dependent unit MST: 13 digits with hyphen (`^\d{10}-\d{3}$`), e.g. `0100000000-001` (or 13 consecutive digits `^\d{13}$` in normalized systems).

## 2. Invoice Form & Serial Symbol (KHMSHDon & KHHDon)

Under Circular 78/2021/TT-BTC (Article 4):
- `KHMSHDon` (Ky hieu mau so hoa don): Single digit `1` through `6`:
  - `1`: Hoa don GTGT (VAT invoice)
  - `2`: Hoa don ban hang (Sales invoice)
  - `3`: Hoa don ban tai san cong
  - `4`: Hoa don ban hang du tru quoc gia
  - `5`: Cac loai hoa don khac (tem, ve, the...)
  - `6`: Cac chung tu duoc in, phat hanh, su dung va quan ly nhu hoa don (phieu xuat kho...)
- `KHHDon` (Ky hieu hoa don): 6 characters `[CK][0-9]{2}[TMNLBG][A-Z]{2}`:
  - Char 1: `C` (Co ma co quan thue - Tax authority code) or `K` (Khong ma - No tax authority code)
  - Chars 2-3: Last 2 digits of the year of issuance (e.g. `26` for 2026)
  - Char 4: Invoice type indicator (`T` = e-invoice by enterprise, `D` = specific e-invoice, `L` = issued per occurrence, `M` = cash register, `N` = internal delivery note, `B` = consignment note, `G` = stamp/ticket)
  - Chars 5-6: Two uppercase letters `AA`-`ZZ` assigned by the taxpayer.
  - Combined example: `1` + `C26TAA` = `1C26TAA`.

## 3. VAT Rates (TSuat)

Valid values under TT 78/2021/TT-BTC:
- `0%`
- `5%`
- `8%` (Resolution 43/101/110/142/174/204 VAT reduction)
- `10%`
- `KCT` (Khong chiu thue - Non-taxable)
- `KKKNT` (Khong ke khai, tinh nop thue - Not declared/taxed)
- `KHAC:x%` (Other rate specified)

## 4. Line Items & Totals Reconciliation

For each line item (`HHDVu`):
- `ThTien` (Line amount before tax) should reconcile with `SLuong * DGia` (within rounding tolerance when `SLuong` and `DGia` are present, except discount/adjustment lines).
- `TThue` (Line VAT amount, if present) should reconcile with `ThTien * rate`.

For invoice totals (`TToan`):
- `TgTCThue` (Total pre-tax amount) = sum of line `ThTien` (accounting for `TChat=3` discount lines if negative/deducted).
- `TgTThue` (Total VAT amount) = sum of VAT across tax rate groups (`THTTLTSuat/LTSuat`) or line `TThue`.
- `TgTTTBSo` (Total payment amount in figures) = `TgTCThue + TgTThue` (within +-1 VND rounding tolerance).

## 5. Digital Signature (DSCKS)

- `DSCKS/NBan/Signature` (XMLDSig `<Signature>` with `<SignedInfo>` and `<SignatureValue>`) must be present for issued seller-signed invoices.
- Tax authority code (`MCCQT`) is present when `KHHDon` starts with `C`.
