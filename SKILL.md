---
name: vn-vietqr-einvoice-toolkit
description: Tạo và kiểm tra chuỗi VietQR NAPAS 247 EMVCo TLV (CRC-16/CCITT-FALSE) và kiểm định file XML/JSON Hóa đơn điện tử Việt Nam theo Nghị định 123/2020/NĐ-CP và Thông tư 78/2021/TT-BTC. Sử dụng khi làm việc với chuyển khoản VietQR, checksum EMVCo Tag 38/62/63, kiểm tra XML hóa đơn GTGT hoặc đối soát hóa đơn với mã QR thanh toán.
---

# Bộ công cụ VietQR NAPAS 247 & Hóa đơn Điện tử Việt Nam

Bộ công cụ không phụ thuộc thư viện ngoài để tạo/kiểm tra payload VietQR NAPAS 247 EMVCo và kiểm định hóa đơn điện tử Việt Nam (Nghị định 123/2020/NĐ-CP và Thông tư 78/2021/TT-BTC).

## Tính năng

1. **VietQR EMVCo và CRC-16/CCITT-FALSE (`scripts/vietqr_crc.py`, `scripts/vietqr_builder.ts`)**:
   - Tạo chuỗi VietQR tĩnh (`11`) và động (`12`) với GUID NAPAS 247 (`A000000727`), tra cứu mã BIN ngân hàng 6 chữ số (VCB, TCB, MBB, ACB, BIDV, CTG, VPB, TPB, v.v.), số tài khoản, tiền tệ VND (`704`), quốc gia (`VN`) và Tag 62 (số hóa đơn, nội dung chuyển khoản).
   - Tính toán và kiểm tra CRC-16/CCITT-FALSE (`0x1021`, khởi tạo `0xFFFF`) cũng như cấu trúc TLV.

2. **Trình kiểm định Hóa đơn điện tử Việt Nam (`scripts/einvoice_validator.py`)**:
   - Phân tích hóa đơn XML (`HDon`/`DLHDon`) và JSON.
   - Kiểm tra mã số thuế 10 hoặc 13 chữ số (`MST`), ký hiệu mẫu số và ký hiệu hóa đơn (`KHMSHDon`, `KHHDon`), ngày lập (`NLap`), thuế suất GTGT (`0%`, `5%`, `8%`, `10%`, `KCT`, `KKKNT`), phép tính chi tiết từng dòng, đối soát tổng tiền (`TgTCThue`, `TgTThue`, `TgTTTBSo`) và chữ ký số XMLDSig (`DSCKS`).

3. **Đối soát Hóa đơn và VietQR (`scripts/invoice_reconcile.js`)**:
   - Đối chiếu số tài khoản ngân hàng người bán (`STKNHang`), đơn vị tiền tệ (`VND`) và tổng tiền thanh toán (`TgTTTBSo`) trên hóa đơn điện tử với chuỗi VietQR.

## Lệnh chạy nhanh

```bash
# Tạo và kiểm tra VietQR từ JSON mẫu (Python)
python scripts/vietqr_crc.py generate --input templates/sample-vietqr.json --verify --json

# Kiểm định XML Hóa đơn điện tử mẫu (Python)
python scripts/einvoice_validator.py templates/sample-einvoice.xml

# Tạo và kiểm tra VietQR (Node 26 TypeScript)
node scripts/vietqr_builder.ts --input templates/sample-vietqr.json

# Đối soát Hóa đơn điện tử và VietQR (Node.js)
node scripts/invoice_reconcile.js --invoice templates/sample-einvoice.xml
```

## Tài liệu tham khảo

- [references/vietqr-emvco-spec.md](references/vietqr-emvco-spec.md)
- [references/einvoice-nd123-tt78-schema.md](references/einvoice-nd123-tt78-schema.md)
