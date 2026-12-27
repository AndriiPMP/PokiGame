$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Не найден интерпретатор виртуального окружения: $Python"
}

$env:QT_QPA_PLATFORM = "offscreen"

Push-Location $ProjectRoot
try {
    & $Python -m unittest discover -s tests -v
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
