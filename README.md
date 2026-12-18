# vn-vietqr-einvoice-toolkit

Bộ công cụ không phụ thuộc thư viện ngoài để tạo/kiểm tra mã **VietQR NAPAS 247** (EMVCo TLV + CRC-16/CCITT-FALSE) và kiểm định **Hóa đơn điện tử Việt Nam** dạng XML/JSON (Nghị định 123/2020/NĐ-CP và Thông tư 78/2021/TT-BTC).

## Tính năng chính

- **Trình tạo và kiểm tra VietQR EMVCo**:
  - Hỗ trợ mã QR tĩnh (`11`) và QR động (`12`).
  - Tích hợp sẵn bảng mã BIN 6 chữ số NAPAS cho các ngân hàng lớn tại Việt Nam (VCB, TCB, MBB, ACB, BIDV, CTG, VPB, TPB, VIB, STB, HDB, SHB, MSB, OCB, EIB, LPB).
  - Hỗ trợ Tag `38` (NAPAS `A000000727`), Tag `53` (`704` VND), Tag `58` (`VN`), Tag `62` (số hóa đơn và nội dung thanh toán) và Tag `63` (CRC-16/CCITT-FALSE, đa thức `0x1021`, giá trị khởi tạo `0xFFFF`).
- **Trình kiểm định Hóa đơn điện tử (NĐ 123/2020 & TT 78/2021)**:
  - Kiểm tra mã số thuế 10 chữ số và 13 chữ số (`MST`).
  - Kiểm tra ký hiệu mẫu số và ký hiệu hóa đơn (`KHMSHDon` và `KHHDon`, ví dụ `1C26TAA`).
  - Kiểm tra phép tính từng dòng hàng hóa, thuế suất GTGT (`0%`, `5%`, `8%`, `10%`, `KCT`, `KKKNT`), đối soát tổng tiền (`TgTCThue`, `TgTThue`, `TgTTTBSo`) và sự hiện diện của chữ ký số (`DSCKS`).
- **Đối soát Hóa đơn và VietQR**:
  - Xác nhận số tài khoản ngân hàng người bán, đơn vị tiền tệ và tổng tiền thanh toán khớp giữa hóa đơn điện tử và chuỗi VietQR.
- **Không phụ thuộc thư viện ngoài**:
  - Chạy thuần bằng Python 3.12 stdlib, Node.js v26+, POSIX Bash và Windows PowerShell.

## Cấu trúc thư mục

- `scripts/vietqr_crc.py`: Công cụ Python tạo chuỗi VietQR TLV và kiểm tra CRC-16.
- `scripts/einvoice_validator.py`: Công cụ Python kiểm định Hóa đơn điện tử XML/JSON.
- `scripts/vietqr_builder.ts`: Công cụ Node 26 TypeScript tạo và kiểm tra mã VietQR.
- `scripts/invoice_reconcile.js`: Công cụ CLI Node.js đối soát hóa đơn điện tử với VietQR.
- `scripts/run_vietqr_einvoice.sh`: Script POSIX Bash chạy quy trình kiểm tra tổng hợp.
- `scripts/Invoke-VietQrEinvoice.ps1`: Script Windows PowerShell chạy quy trình kiểm tra tổng hợp.
- `templates/sample-vietqr.json`: Mẫu cấu hình VietQR tổng hợp.
- `templates/sample-einvoice.xml`: Mẫu hóa đơn điện tử GTGT XML.
- `references/vietqr-emvco-spec.md`: Tài liệu đặc tả kỹ thuật EMVCo / NAPAS 247.
- `references/einvoice-nd123-tt78-schema.md`: Quy tắc kiểm định theo NĐ 123/2020 và TT 78/2021.

## Hướng dẫn sử dụng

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

### Script tổng hợp

```bash
bash scripts/run_vietqr_einvoice.sh
```

```powershell
.\scripts\Invoke-VietQrEinvoice.ps1
```

## Giấy phép

Giấy phép MIT (c) 2026 Cộng đồng Doanh nghiệp Việt Nam (VBC).

## Hệ sinh thái AI Skill VBC
- Khám phá và cài đặt nhanh toàn bộ **1.166+ AI Skill** của VBC tại: [vbc-skill-cli](https://github.com/vbc-official/vbc-skill-cli)
