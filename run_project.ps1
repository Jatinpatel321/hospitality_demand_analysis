$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = @('.venv\Scripts\python.exe','venv\Scripts\python.exe') | Where-Object {Test-Path $_} | Select-Object -First 1
if (!$python) {throw 'Create .venv first.'}
& $python -c "import uvicorn,openpyxl,backend.app.main"
if ($LASTEXITCODE) {throw 'Install requirements.txt in the project environment.'}
Get-Command node.exe,npm.cmd | Out-Null
if (!(Test-Path frontend\node_modules\vite\bin\vite.js)) {throw 'Run npm.cmd --prefix frontend ci first.'}
function Start-DashboardServer($port,$exe,$arguments,$directory,$url) {
    $child = $null
    $listeners = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
    if ($port -notin $listeners.Port) {
        $child = Start-Process -FilePath $exe -ArgumentList $arguments -WorkingDirectory $directory -WindowStyle Hidden -PassThru -RedirectStandardError "$PSScriptRoot\$port-error.log" -RedirectStandardOutput "$PSScriptRoot\$port.log"
        Write-Host "Started PID $($child.Id)"
    }
    for ($i=0;$i -lt 60;$i++){
        try {
            if ((Invoke-WebRequest -UseBasicParsing $url -TimeoutSec 5).Content -match 'HospitalityIQ') {
                Write-Host "http://localhost:$port"
                return
            }
        } catch {}
        if (!$child -or $child.HasExited) {break}
        Start-Sleep -Seconds 1
    }
    throw "Port $port occupied or server unavailable. See $port-error.log"
}
$port = 8000
$probe = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,8000)
try { $probe.Start() } catch {
    try { $null = Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 2 }
    catch { $port = 8800 }
} finally { $probe.Stop() }
$env:IQ_PORT = "$port"
Start-DashboardServer $port (Resolve-Path $python).Path "-m uvicorn backend.app.main:app --port $port" $PSScriptRoot "http://127.0.0.1:$port/openapi.json"
Write-Host "http://localhost:$port/docs"
Start-DashboardServer 5173 (Get-Command node.exe).Source 'node_modules/vite/bin/vite.js' "$PSScriptRoot\frontend" 'http://localhost:5173'
