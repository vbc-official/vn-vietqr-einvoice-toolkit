#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");

function crc16CcittFalse(input) {
  const bytes = Buffer.from(input, "utf8");
  let crc = 0xffff;
  for (const b of bytes) {
    crc ^= b << 8;
    for (let i = 0; i < 8; i += 1) {
      if ((crc & 0x8000) !== 0) {
        crc = ((crc << 1) ^ 0x1021) & 0xffff;
      } else {
        crc = (crc << 1) & 0xffff;
      }
    }
  }
  return crc.toString(16).toUpperCase().padStart(4, "0");
}

function parseTlv(payload) {
  const buf = Buffer.from(payload, "utf8");
  const map = new Map();
  let offset = 0;
  while (offset < buf.length) {
    if (offset + 4 > buf.length) {
      throw new Error(`Truncated TLV at offset ${offset}`);
    }
    const tag = buf.subarray(offset, offset + 2).toString("ascii");
    const len = Number(buf.subarray(offset + 2, offset + 4).toString("ascii"));
    const start = offset + 4;
    const end = start + len;
    if (Number.isNaN(len) || end > buf.length) {
      throw new Error(`Invalid TLV length for tag ${tag}`);
    }
    map.set(tag, buf.subarray(start, end).toString("utf8"));
    offset = end;
  }
  return map;
}

function extractXmlTag(xml, tagName) {
  const re = new RegExp(`<${tagName}>\\s*([^<]*)\\s*</${tagName}>`, "i");
  const match = xml.match(re);
  return match ? match[1].trim() : null;
}

function loadInvoiceSummary(filePath) {
  const raw = fs.readFileSync(filePath, "utf8");
  if (filePath.toLowerCase().endsWith(".xml")) {
    return {
      invoiceSymbol: `${extractXmlTag(raw, "KHMSHDon") || ""}${extractXmlTag(raw, "KHHDon") || ""}`,
      invoiceNumber: extractXmlTag(raw, "SHDon"),
      currency: extractXmlTag(raw, "DVTTe") || "VND",
      sellerMst: extractXmlTag(raw, "MST"),
      sellerAccount: extractXmlTag(raw, "STKNHang"),
      grandTotal: extractXmlTag(raw, "TgTTTBSo"),
    };
  }
  const json = JSON.parse(raw);
  return {
    invoiceSymbol: `${json.KHMSHDon || ""}${json.KHHDon || ""}`,
    invoiceNumber: json.SHDon || null,
    currency: json.DVTTe || "VND",
    sellerMst: json.seller ? json.seller.MST : null,
    sellerAccount: json.seller ? json.seller.STKNHang : null,
    grandTotal: json.totals ? String(json.totals.TgTTTBSo) : null,
  };
}

function reconcile(invoicePath, qrPayload) {
  const errors = [];
  const invoice = loadInvoiceSummary(invoicePath);
  const top = parseTlv(qrPayload.trim());

  const providedCrc = (top.get("63") || "").toUpperCase();
  const expectedCrc = crc16CcittFalse(qrPayload.trim().slice(0, -4));
  if (providedCrc !== expectedCrc) {
    errors.push(`VietQR CRC mismatch: provided ${providedCrc}, expected ${expectedCrc}`);
  }

  let qrAccount = null;
  if (top.has("38")) {
    const sub38 = parseTlv(top.get("38"));
    if (sub38.has("01")) {
      const ben = parseTlv(sub38.get("01"));
      qrAccount = ben.get("01") || null;
    }
  }

  const qrAmount = top.get("54") || null;
  const qrCurrency = top.get("53") || null;

  if (invoice.currency === "VND" && qrCurrency !== "704") {
    errors.push(`Currency mismatch: invoice=${invoice.currency}, VietQR Tag 53=${qrCurrency}`);
  }

  if (invoice.sellerAccount && qrAccount && invoice.sellerAccount !== qrAccount) {
    errors.push(`Account mismatch: invoice STKNHang=${invoice.sellerAccount}, VietQR=${qrAccount}`);
  }

  if (invoice.grandTotal && qrAmount) {
    const invNum = Number(invoice.grandTotal);
    const qrNum = Number(qrAmount);
    if (Math.abs(invNum - qrNum) > 1) {
      errors.push(`Amount mismatch: invoice TgTTTBSo=${invNum}, VietQR Tag 54=${qrNum}`);
    }
  } else if (!qrAmount) {
    errors.push("VietQR payload does not specify Tag 54 amount for reconciliation");
  }

  return {
    reconciled: errors.length === 0,
    invoice,
    vietqr: {
      accountNumber: qrAccount,
      amount: qrAmount,
      currency: qrCurrency,
      crcValid: providedCrc === expectedCrc,
    },
    errors,
  };
}

function main() {
  const args = process.argv.slice(2);
  const rootDir = path.resolve(__dirname, "..");
  let invoicePath = path.join(rootDir, "templates", "sample-einvoice.xml");
  let qrPayload = null;

  for (let i = 0; i < args.length; i += 1) {
    if (args[i] === "--invoice" && args[i + 1]) {
      invoicePath = path.resolve(args[i + 1]);
      i += 1;
    } else if (args[i] === "--qr" && args[i + 1]) {
      qrPayload = args[i + 1];
      i += 1;
    }
  }

  if (!qrPayload) {
    const sampleQrCfg = JSON.parse(
      fs.readFileSync(path.join(rootDir, "templates", "sample-vietqr.json"), "utf8")
    );
    const ben = `0006${sampleQrCfg.bankBin}01${String(sampleQrCfg.accountNumber.length).padStart(2, "0")}${sampleQrCfg.accountNumber}`;
    const tag38 = `0010A00000072701${String(ben.length).padStart(2, "0")}${ben}0208${sampleQrCfg.serviceCode || "QRIBFTTA"}`;
    const amtStr = String(sampleQrCfg.amount);
    const body =
      `00020101021238${String(tag38.length).padStart(2, "0")}${tag38}` +
      `530370454${String(amtStr.length).padStart(2, "0")}${amtStr}5802VN6304`;
    qrPayload = body + crc16CcittFalse(body);
  }

  const result = reconcile(invoicePath, qrPayload);
  console.log(JSON.stringify(result, null, 2));
  process.exit(result.reconciled ? 0 : 1);
}

main();
