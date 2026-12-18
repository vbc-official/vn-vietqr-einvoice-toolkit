<#
.SYNOPSIS
    Runs the VietQR generation/verification, E-Invoice validation, and reconciliation pipeline.
.DESCRIPTION
    Executes vietqr_crc.py, einvoice_validator.py, and invoice_reconcile.js using the provided
    VietQR JSON config and E-Invoice XML/JSON file (defaults to synthetic templates).
.PARAMETER QrInput
    Path to the VietQR JSON configuration file.
.PARAMETER InvoiceInput
    Path to the E-Invoice XML or JSON file.
.PARAMETER PythonExe
    Python 3.12+ executable path or command name.
#>
[CmdletBinding()]
param(
    [string]$QrInput,
    [string]$InvoiceInput,
    [string]$PythonExe = "python"
)

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
if (-not $QrInput) {
    $QrInput = Join-Path $RootDir "templates\sample-vietqr.json"
}
if (-not $InvoiceInput) {
    $InvoiceInput = Join-Path $RootDir "templates\sample-einvoice.xml"
}

Write-Host "[1/3] Generating and verifying VietQR from $QrInput" -ForegroundColor Cyan
$qrJsonRaw = & $PythonExe (Join-Path $PSScriptRoot "vietqr_crc.py") generate --input $QrInput --verify --json
if ($LASTEXITCODE -ne 0) {
    throw "vietqr_crc.py failed with exit code $LASTEXITCODE"
}
$qrJsonRaw | Write-Host
$qrObj = $qrJsonRaw | ConvertFrom-Json
$qrPayload = $qrObj.payload

Write-Host "[2/3] Validating E-Invoice $InvoiceInput" -ForegroundColor Cyan
& $PythonExe (Join-Path $PSScriptRoot "einvoice_validator.py") $InvoiceInput
if ($LASTEXITCODE -ne 0) {
    throw "einvoice_validator.py failed with exit code $LASTEXITCODE"
}

Write-Host "[3/3] Reconciling E-Invoice and VietQR" -ForegroundColor Cyan
& node (Join-Path $PSScriptRoot "invoice_reconcile.js") --invoice $InvoiceInput --qr $qrPayload
if ($LASTEXITCODE -ne 0) {
    throw "invoice_reconcile.js failed with exit code $LASTEXITCODE"
}
