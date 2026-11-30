# Arranca las cinco API en memoria para el proxy de Vite.
# Auth: 8010. Patients: 8011. Appointments: 8012. Records: 8013. Notifications: 8014.

$ErrorActionPreference = "Stop"
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$python = Join-Path $repo "backend\.venv\Scripts\python.exe"
$common = Join-Path $repo "backend\common"
$logs = Join-Path $env:TEMP "medicore-apis"
New-Item -ItemType Directory -Force -Path $logs | Out-Null

Remove-Item Env:AUTH_DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:PATIENTS_DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:APPOINTMENTS_DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:RECORDS_DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:NOTIFICATIONS_DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:RABBITMQ_URL -ErrorAction SilentlyContinue
Remove-Item Env:JWT_PRIVATE_KEY_PATH -ErrorAction SilentlyContinue
Remove-Item Env:JWT_PUBLIC_KEY_PATH -ErrorAction SilentlyContinue
$env:PYTHONPATH = $common
$env:INTERNAL_SERVICE_TOKEN = "local-internal-token"

function Start-Api([string]$service, [int]$port) {
    $out = Join-Path $logs "$service.out"
    $err = Join-Path $logs "$service.err"
    Start-Process -FilePath $python -WorkingDirectory (Join-Path $repo "backend\$service") `
        -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$port") `
        -RedirectStandardOutput $out -RedirectStandardError $err -WindowStyle Hidden
}

Start-Api "auth-service" 8010
$ready = $false
for ($try = 0; $try -lt 30; $try++) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:8010/health/live"
        if ($response.StatusCode -eq 200) { $ready = $true; break }
    } catch { Start-Sleep -Milliseconds 300 }
}
if (-not $ready) { throw "Auth no respondió. Revisa $logs\auth-service.err" }

$key = Join-Path $logs "public.pem"
Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:8010/internal/public-key" `
    -Headers @{ "X-Internal-Token" = "local-internal-token" } -OutFile $key
$env:JWT_PUBLIC_KEY_PATH = $key
$env:AUTH_BASE_URL = "http://127.0.0.1:8010"
$env:PATIENTS_BASE_URL = "http://127.0.0.1:8011"
Start-Api "patients-service" 8011
Start-Api "appointments-service" 8012
Start-Api "medical-records-service" 8013
Start-Api "notifications-service" 8014
Write-Output "API locales en 8010-8014. Registros en $logs"
