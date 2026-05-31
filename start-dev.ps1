$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Frontend = Join-Path $Root "frontend"
$Backend = Join-Path $Root "backend"
$Python = Join-Path $Root ".venv\Scripts\python.exe"

if (!(Test-Path $Python)) {
  Write-Error "Missing .venv. Run: python -m venv .venv"
  exit 1
}

$frontendProcess = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev", "--", "--host", "127.0.0.1", "--port", "3000" -WorkingDirectory $Frontend -RedirectStandardOutput (Join-Path $Frontend "vite.out.log") -RedirectStandardError (Join-Path $Frontend "vite.err.log") -PassThru
$backendProcess = Start-Process -FilePath $Python -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory $Backend -RedirectStandardOutput (Join-Path $Backend "uvicorn.out.log") -RedirectStandardError (Join-Path $Backend "uvicorn.err.log") -PassThru

Write-Host "Frontend: http://localhost:3000"
Write-Host "Backend:  http://localhost:8000"
Write-Host "Frontend PID: $($frontendProcess.Id)"
Write-Host "Backend PID:  $($backendProcess.Id)"
