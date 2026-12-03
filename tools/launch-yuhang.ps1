$ErrorActionPreference = 'Stop'
$sceneRoot = Split-Path -Parent $PSScriptRoot
$sceneUrl = 'http://127.0.0.1:4176/'
$sceneRunning = $false
try {
    $sceneResponse = Invoke-WebRequest -Uri ($sceneUrl + 'app/full-game.mjs') -TimeoutSec 2 -UseBasicParsing
    $sceneRunning = $sceneResponse.StatusCode -eq 200
} catch {}
if (-not $sceneRunning) {
    $sceneNode = (Get-Command node -ErrorAction Stop).Source
    $env:PAL_PORT = '4176'
    Start-Process -FilePath $sceneNode -ArgumentList 'tools/server.mjs' -WorkingDirectory $sceneRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $sceneRoot 'qa/server.log') -RedirectStandardError (Join-Path $sceneRoot 'qa/server-error.log')
    for ($sceneAttempt = 0; $sceneAttempt -lt 20; $sceneAttempt++) {
        Start-Sleep -Milliseconds 250
        try {
            $sceneResponse = Invoke-WebRequest -Uri $sceneUrl -TimeoutSec 1 -UseBasicParsing
            if ($sceneResponse.StatusCode -eq 200) { $sceneRunning = $true; break }
        } catch {}
    }
}
if (-not $sceneRunning) { throw 'The local game server could not start. See qa/server-error.log.' }
Start-Process $sceneUrl
