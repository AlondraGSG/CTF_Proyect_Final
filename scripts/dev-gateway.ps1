# Gateway local: Postgres, RabbitMQ, cinco API y Nginx.
# HTTP en todas las interfaces, puerto 8080. TLS solo en 127.0.0.1:8443. El certificado no se versiona.

$ErrorActionPreference = "Stop"
$repo = Resolve-Path (Join-Path $PSScriptRoot "..")
$python = Join-Path $repo "backend\.venv\Scripts\python.exe"
$docker = "docker"
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    $docker = "C:\Program Files\Docker\Docker\resources\bin\docker.exe"
}
$logs = Join-Path $env:TEMP "medicore-apis"
$certs = Join-Path $env:TEMP "medicore-gateway-certs"
New-Item -ItemType Directory -Force -Path $logs | Out-Null

function Stop-Port([int]$port) {
    $listeners = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    foreach ($listener in $listeners) {
        if ($listener.OwningProcess -gt 0) {
            Stop-Process -Id $listener.OwningProcess -Force -ErrorAction SilentlyContinue
        }
    }
}

8010, 8011, 8012, 8013, 8014 | ForEach-Object { Stop-Port $_ }
& $docker rm -f medicore-gateway 2>$null | Out-Null

& $docker compose -f (Join-Path $repo "infrastructure\docker\compose.data.yml") up -d
$healthy = $false
for ($try = 0; $try -lt 40; $try++) {
    $state = & $docker inspect --format "{{.State.Health.Status}}" medicore-data-postgres-1 2>$null
    if ($state -eq "healthy") { $healthy = $true; break }
    Start-Sleep -Seconds 2
}
if (-not $healthy) { throw "Postgres no quedó healthy." }

Remove-Item Env:JWT_PRIVATE_KEY_PATH -ErrorAction SilentlyContinue
Remove-Item Env:JWT_PUBLIC_KEY_PATH -ErrorAction SilentlyContinue
$env:PYTHONPATH = Join-Path $repo "backend\common"
$env:INTERNAL_SERVICE_TOKEN = "local-internal-token"
$env:AUTH_DATABASE_URL = "postgresql+psycopg://medicore_auth:local-auth-password@127.0.0.1:5432/medicore_auth"
$env:PATIENTS_DATABASE_URL = "postgresql+psycopg://medicore_patients:local-patients-password@127.0.0.1:5432/medicore_patients"
$env:APPOINTMENTS_DATABASE_URL = "postgresql+psycopg://medicore_appointments:local-appointments-password@127.0.0.1:5432/medicore_appointments"
$env:RECORDS_DATABASE_URL = "postgresql+psycopg://medicore_records:local-records-password@127.0.0.1:5432/medicore_records"
$env:NOTIFICATIONS_DATABASE_URL = "postgresql+psycopg://medicore_notifications:local-notifications-password@127.0.0.1:5432/medicore_notifications"
$env:RABBITMQ_URL = "amqp://medicore:local-rabbit-password@127.0.0.1:5672/"
$env:AUTH_BASE_URL = "http://127.0.0.1:8010"
$env:PATIENTS_BASE_URL = "http://127.0.0.1:8011"

function Start-Api([string]$service, [int]$port) {
    Start-Process -FilePath $python -WorkingDirectory (Join-Path $repo "backend\$service") `
        -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$port") `
        -RedirectStandardOutput (Join-Path $logs "$service.out") `
        -RedirectStandardError (Join-Path $logs "$service.err") `
        -WindowStyle Hidden
}

function Wait-Live([int]$port, [string]$name) {
    for ($try = 0; $try -lt 40; $try++) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$port/health/live"
            if ($response.StatusCode -eq 200) { return }
        } catch { Start-Sleep -Milliseconds 400 }
    }
    throw "$name no respondió. Revisa $logs\$name.err"
}

Start-Api "auth-service" 8010
Wait-Live 8010 "auth-service"
$key = Join-Path $logs "public.pem"
Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:8010/internal/public-key" `
    -Headers @{ "X-Internal-Token" = "local-internal-token" } -OutFile $key
$env:JWT_PUBLIC_KEY_PATH = $key
Start-Api "patients-service" 8011
Start-Api "appointments-service" 8012
Start-Api "medical-records-service" 8013
Start-Api "notifications-service" 8014
Wait-Live 8011 "patients-service"
Wait-Live 8012 "appointments-service"
Wait-Live 8013 "medical-records-service"
Wait-Live 8014 "notifications-service"

Push-Location (Join-Path $repo "frontend")
npm run build
if ($LASTEXITCODE -ne 0) { throw "El build del frontend falló." }
Pop-Location

& $python (Join-Path $repo "scripts\issue_dev_cert.py") $certs
$config = Join-Path $repo "infrastructure\nginx\nginx.conf"
$proxy = Join-Path $repo "infrastructure\nginx\proxy_params.conf"
$dist = Join-Path $repo "frontend\dist"
& $docker run -d --name medicore-gateway --add-host=host.docker.internal:host-gateway `
    -p 8080:8080 -p 127.0.0.1:8443:8443 `
    -v "${config}:/etc/nginx/nginx.conf:ro" `
    -v "${proxy}:/etc/nginx/proxy_params.conf:ro" `
    -v "${certs}:/etc/nginx/certs:ro" `
    -v "${dist}:/usr/share/nginx/html:ro" `
    nginx:1.30-alpine | Out-Null

$gateway = $false
for ($try = 0; $try -lt 20; $try++) {
    try {
        $page = Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:8080/"
        if ($page.StatusCode -eq 200) { $gateway = $true; break }
    } catch { Start-Sleep -Milliseconds 400 }
}
if (-not $gateway) {
    & $docker logs medicore-gateway
    throw "El gateway no respondió en el puerto 8080."
}
Write-Output "Gateway en http://127.0.0.1:8080 y, desde la LAN, en el puerto 8080 de esta PC."
Write-Output "HTTPS sigue solo en https://127.0.0.1:8443. El certificado es local y el navegador lo marcará como no confiable."
