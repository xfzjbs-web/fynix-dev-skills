# Manually open Codex's own reviewer, inspect status, or pause local reminders.
# This helper never writes Codex trust settings or starts a model turn.
param(
    [ValidateSet('Status', 'Review', 'Pause', 'Resume')]
    [string] $Action = 'Status'
)
$ErrorActionPreference = 'Stop'
$stateDir = Join-Path $HOME '.codex\fynix-reminders'
$marker = Join-Path $stateDir 'disabled'
if ($Action -eq 'Pause') {
    [void] [System.IO.Directory]::CreateDirectory($stateDir)
    if (-not (Test-Path -LiteralPath $marker)) {
        [System.IO.File]::Create($marker).Dispose()
    }
    Write-Output 'Fynix reminders paused.'
    return
}
if ($Action -eq 'Resume') {
    if (Test-Path -LiteralPath $marker -PathType Leaf) {
        Remove-Item -LiteralPath $marker
    }
    Write-Output 'Fynix pause cleared. Codex trust is still required.'
    return
}

$package = Get-AppxPackage -Name OpenAI.Codex | Select-Object -First 1
if ($package) {
    $cli = Join-Path $package.InstallLocation 'app\resources\codex.exe'
}
if (-not $cli -or -not (Test-Path -LiteralPath $cli -PathType Leaf)) {
    $cli = (Get-Command codex.exe -CommandType Application -ErrorAction Stop).Source
}
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    if ($Action -eq 'Review') {
        Write-Output 'Enter /hooks in Codex. Review only Fynix PreToolUse and PostToolUse pointing to scripts/fynix_hooks.py.'
        # Keep the local reviewer independent of the active development server.
        & $cli --no-daemon
    } else {
        $python = Join-Path $HOME 'AppData\Local\Python\pythoncore-3.14-64\python.exe'
        & $python -I -S -B -X utf8 (Join-Path $PSScriptRoot 'fynix_hooks.py') --stats
        $envPath = $env:PATH
        try {
            $env:PATH = (Split-Path -Parent $cli) + ';' + $env:PATH
            & $python -I -S -B -X utf8 (Join-Path $PSScriptRoot 'inspect_hooks.py')
        } finally {
            $env:PATH = $envPath
        }
    }
} finally {
    Pop-Location
}
