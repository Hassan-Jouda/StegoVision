$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    $python = if (Test-Path ".venv/Scripts/python.exe") { ".venv/Scripts/python.exe" } else { "python" }
    & $python -m pip install -r requirements.txt
    if ($LASTEXITCODE) { throw "Dependency installation failed" }
    & $python -m pytest -q
    if ($LASTEXITCODE) { throw "Tests failed" }
    & $python -m PyInstaller --noconfirm StegoVision.spec
    if ($LASTEXITCODE) { throw "Build failed" }
} finally { Pop-Location }
