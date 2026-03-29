$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$debugDir = Join-Path $root "debug"

if (Test-Path $debugDir) {
    Remove-Item $debugDir -Recurse -Force
}

New-Item -ItemType Directory -Path $debugDir | Out-Null
Write-Output "Debug directory reset: $debugDir"
