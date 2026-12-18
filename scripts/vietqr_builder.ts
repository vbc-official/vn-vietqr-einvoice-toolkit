import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

interface VietQrConfig {
  qrType?: string;
  bankCode?: string;
  bankBin?: string;
  accountNumber: string;
  serviceCode?: string;
  amount?: number | string;
  currency?: string;
  countryCode?: string;
  merchantName?: string;
  merchantCity?: string;
  billNumber?: string;
  purpose?: string;
}

interface VerificationResult {
  valid: boolean;
  crcValid: boolean;
  providedCrc: string;
  expectedCrc: string;
  qrType: string | null;
  amount: string | null;
  bankBin: string | null;
  accountNumber: string | null;
  errors: string[];
}

const NAPAS_GUID = "A000000727";

const BANK_BINS: Record<string, string> = {
  VCB: "970436",
  TCB: "970407",
  MBB: "970422",
  ACB: "970416",
  BIDV: "970418",
  CTG: "970415",
  VPB: "970432",
  TPB: "970423",
  VIB: "970441",
  STB: "970403",
  HDB: "970437",
  SHB: "970443",
  MSB: "970426",
  OCB: "970448",
  EIB: "970431",
  LPB: "970449",
};

export function crc16CcittFalse(input: string): string {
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

function formatTlv(tag: string, value: string): string {
  const byteLen = Buffer.byteLength(value, "utf8");
  if (byteLen > 99) {
    throw new Error(`TLV value for tag ${tag} exceeds 99 bytes (${byteLen})`);
  }
  return `${tag}${String(byteLen).padStart(2, "0")}${value}`;
}

function parseTlv(payload: string): Array<[string, string]> {
  const buf = Buffer.from(payload, "utf8");
  const items: Array<[string, string]> = [];
  let offset = 0;
  while (offset < buf.length) {
    if (offset + 4 > buf.length) {
      throw new Error(`Truncated TLV header at offset ${offset}`);
    }
    const tag = buf.subarray(offset, offset + 2).toString("ascii");
    const lenStr = buf.subarray(offset + 2, offset + 4).toString("ascii");
    if (!/^\d{2}$/.test(tag) || !/^\d{2}$/.test(lenStr)) {
      throw new Error(`Invalid TLV tag/length at offset ${offset}: ${tag}${lenStr}`);
    }
    const len = Number(lenStr);
    const valStart = offset + 4;
    const valEnd = valStart + len;
    if (valEnd > buf.length) {
      throw new Error(`Tag ${tag} length ${len} exceeds payload bounds`);
    }
    items.push([tag, buf.subarray(valStart, valEnd).toString("utf8")]);
    offset = valEnd;
  }
  return items;
}

export function buildVietQr(cfg: VietQrConfig): string {
  const qrRaw = (cfg.qrType ?? "dynamic").trim().toLowerCase();
  const initiationMethod = qrRaw === "static" || qrRaw === "11" ? "11" : "12";
  const bin = cfg.bankBin?.trim() || (cfg.bankCode ? BANK_BINS[cfg.bankCode.trim().toUpperCase()] : "");
  if (!/^\d{6}$/.test(bin)) {
    throw new Error(`Invalid or missing 6-digit NAPAS bank BIN: ${bin}`);
  }
  const account = cfg.accountNumber.trim();
  if (!account || account.length > 19) {
    throw new Error("accountNumber must be 1 to 19 characters");
  }
  const serviceCode = (cfg.serviceCode ?? "QRIBFTTA").trim().toUpperCase();
  const currency = (cfg.currency ?? "704").trim();
  const countryCode = (cfg.countryCode ?? "VN").trim().toUpperCase();

  const beneficiary = formatTlv("00", bin) + formatTlv("01", account);
  const tag38 = formatTlv("00", NAPAS_GUID) + formatTlv("01", beneficiary) + formatTlv("02", serviceCode);

  const parts: string[] = [
    formatTlv("00", "01"),
    formatTlv("01", initiationMethod),
    formatTlv("38", tag38),
    formatTlv("53", currency),
  ];

  if (cfg.amount !== undefined && String(cfg.amount).trim() !== "") {
    parts.push(formatTlv("54", String(cfg.amount).trim()));
  }
  parts.push(formatTlv("58", countryCode));

  if (cfg.merchantName) {
    parts.push(formatTlv("59", cfg.merchantName.trim().slice(0, 25)));
  }
  if (cfg.merchantCity) {
    parts.push(formatTlv("60", cfg.merchantCity.trim().slice(0, 15)));
  }

  const tag62Parts: string[] = [];
  if (cfg.billNumber) {
    tag62Parts.push(formatTlv("01", cfg.billNumber.trim()));
  }
  if (cfg.purpose) {
    tag62Parts.push(formatTlv("08", cfg.purpose.trim()));
  }
  if (tag62Parts.length > 0) {
    parts.push(formatTlv("62", tag62Parts.join("")));
  }

  const body = `${parts.join("")}6304`;
  return `${body}${crc16CcittFalse(body)}`;
}

export function verifyVietQr(payload: string): VerificationResult {
  const errors: string[] = [];
  const cleaned = payload.trim();
  let topMap = new Map<string, string>();
  try {
    const parsed = parseTlv(cleaned);
    topMap = new Map(parsed);
    const last = parsed[parsed.length - 1];
    if (!last || last[0] !== "63" || last[1].length !== 4) {
      errors.push("Tag 63 must be the final 4-character CRC tag");
    }
  } catch (err) {
    return {
      valid: false,
      crcValid: false,
      providedCrc: "",
      expectedCrc: "",
      qrType: null,
      amount: null,
      bankBin: null,
      accountNumber: null,
      errors: [(err as Error).message],
    };
  }

  if (topMap.get("00") !== "01") errors.push("Tag 00 must be '01'");
  if (topMap.get("53") !== "704") errors.push("Tag 53 must be '704'");
  if (topMap.get("58") !== "VN") errors.push("Tag 58 must be 'VN'");

  let bankBin: string | null = null;
  let accountNumber: string | null = null;
  const tag38Raw = topMap.get("38");
  if (!tag38Raw) {
    errors.push("Missing Tag 38");
  } else {
    try {
      const sub38 = new Map(parseTlv(tag38Raw));
      if (sub38.get("00") !== NAPAS_GUID) {
        errors.push(`Tag 38.00 GUID must be ${NAPAS_GUID}`);
      }
      const benRaw = sub38.get("01");
      if (benRaw) {
        const ben = new Map(parseTlv(benRaw));
        bankBin = ben.get("00") ?? null;
        accountNumber = ben.get("01") ?? null;
      } else {
        errors.push("Missing Tag 38.01 beneficiary");
      }
    } catch (err) {
      errors.push(`Tag 38 parse error: ${(err as Error).message}`);
    }
  }

  const providedCrc = (topMap.get("63") ?? "").toUpperCase();
  const expectedCrc = crc16CcittFalse(cleaned.slice(0, -4));
  const crcValid = providedCrc === expectedCrc;
  if (!crcValid) {
    errors.push(`CRC mismatch: provided ${providedCrc}, expected ${expectedCrc}`);
  }

  return {
    valid: errors.length === 0,
    crcValid,
    providedCrc,
    expectedCrc,
    qrType: topMap.get("01") === "11" ? "static" : topMap.get("01") === "12" ? "dynamic" : null,
    amount: topMap.get("54") ?? null,
    bankBin,
    accountNumber,
    errors,
  };
}

function runCli(): void {
  const args = process.argv.slice(2);
  const currentDir = dirname(fileURLToPath(import.meta.url));
  const defaultInput = resolve(currentDir, "..", "templates", "sample-vietqr.json");

  if (args[0] === "--verify" && args[1]) {
    const res = verifyVietQr(args[1]);
    console.log(JSON.stringify(res, null, 2));
    process.exit(res.valid ? 0 : 1);
  }

  let inputPath = defaultInput;
  const inputIdx = args.indexOf("--input");
  if (inputIdx !== -1 && args[inputIdx + 1]) {
    inputPath = resolve(args[inputIdx + 1]);
  }

  const config = JSON.parse(readFileSync(inputPath, "utf8")) as VietQrConfig;
  const payload = buildVietQr(config);
  const verification = verifyVietQr(payload);
  console.log(JSON.stringify({ payload, verification }, null, 2));
  process.exit(verification.valid ? 0 : 1);
}

runCli();
