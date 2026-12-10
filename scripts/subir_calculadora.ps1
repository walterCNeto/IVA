$ErrorActionPreference = "Stop"
$calc = Join-Path $PSScriptRoot "..\vendor\calculadora-rtc-regime-regular"
Push-Location $calc
if (-not (Test-Path calculadora\db\calculadora-pro.db)) {
  mkdir calculadora\db -Force | Out-Null
  .\mvnw.cmd flyway:migrate "-Dflyway.configFiles=flyway\flyway-pro.conf" --batch-mode --errors
}
if (-not (Test-Path target\api-regime-geral.jar)) { .\mvnw.cmd -q -DskipTests package }
Start-Process java -ArgumentList "-Dspring.profiles.active=offline","-jar","target\api-regime-geral.jar" -RedirectStandardOutput ..\..\calculadora.log -RedirectStandardError ..\..\calculadora.err -WindowStyle Hidden
Pop-Location
Write-Host "Calculadora subindo em http://localhost:8080/api/swagger-ui.html"
