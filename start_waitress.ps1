$ErrorActionPreference = "Stop"

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    throw "Ambiente virtual nao encontrado. Execute: python -m venv .venv"
}

& ".\.venv\Scripts\waitress-serve.exe" --host 127.0.0.1 --port 5005 run:app
