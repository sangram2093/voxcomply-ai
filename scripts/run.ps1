param([int]$Port = 8000)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$scopedAdc = Join-Path (Get-Location) '.runtime/gcloud/application_default_credentials.json'
if (Test-Path -LiteralPath $scopedAdc) {
    $env:GOOGLE_APPLICATION_CREDENTIALS = $scopedAdc
}
& .\.venv\Scripts\python.exe -m uvicorn backend.main:create_app --factory --host 127.0.0.1 --port $Port --ws-max-size 8192
exit $LASTEXITCODE
