#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

QR_INPUT="${1:-${ROOT_DIR}/templates/sample-vietqr.json}"
INVOICE_INPUT="${2:-${ROOT_DIR}/templates/sample-einvoice.xml}"

echo "[1/3] Generating and verifying VietQR from: ${QR_INPUT}"
QR_JSON="$("${PYTHON_BIN}" "${SCRIPT_DIR}/vietqr_crc.py" generate --input "${QR_INPUT}" --verify --json)"
echo "${QR_JSON}"

QR_PAYLOAD="$("${PYTHON_BIN}" -c "import json, sys; print(json.loads(sys.stdin.read())['payload'])" <<< "${QR_JSON}")"

echo "[2/3] Validating E-Invoice: ${INVOICE_INPUT}"
"${PYTHON_BIN}" "${SCRIPT_DIR}/einvoice_validator.py" "${INVOICE_INPUT}"

echo "[3/3] Reconciling E-Invoice and VietQR..."
node "${SCRIPT_DIR}/invoice_reconcile.js" --invoice "${INVOICE_INPUT}" --qr "${QR_PAYLOAD}"
