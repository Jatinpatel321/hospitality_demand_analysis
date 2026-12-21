$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$app = Join-Path $projectRoot "dashboard\app.py"

if (-not (Test-Path -LiteralPath $python)) {
    throw "Project virtual environment not found. Create .venv and install requirements.txt first."
}

if (-not (Test-Path -LiteralPath $app)) {
    throw "Streamlit application entry point is missing: $app"
}

& $python -m streamlit run $app --server.address 127.0.0.1 --server.port 8501 --server.headless true
exit $LASTEXITCODE
