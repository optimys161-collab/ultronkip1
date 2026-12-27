$ErrorActionPreference = 'Stop'

function Require-Command([string]$Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Missing prerequisite: $Name"
    }
}

if (-not $IsWindows -and $env:OS -ne 'Windows_NT') {
    throw 'Run this script on Windows 11 x64, not inside WSL or Linux.'
}

Require-Command 'uv'
Require-Command 'python'
Require-Command 'node'
Require-Command 'npm'
Require-Command 'rustc'
Require-Command 'cargo'

$py = python --version 2>&1
if ($py -notmatch 'Python 3\.(11|12|13)\.') {
    throw "OpenUltron requires Python 3.11–3.13; found: $py"
}
$node = node --version
if ([version]($node.TrimStart('v')) -lt [version]'22.22.0') {
    throw "Node.js 22.22.0 or newer is required; found: $node"
}
$npm = npm --version
if ([version]$npm -lt [version]'11.19.0' -or [version]$npm -ge [version]'12.0.0') {
    throw "npm 11.19.x is required; found: $npm"
}

Write-Host 'Installing Python desktop dependencies into the project virtual environment...'
uv sync --extra desktop --extra voice --extra ultron-desktop --extra browser
if ($LASTEXITCODE -ne 0) { throw 'uv sync failed' }

Push-Location (Join-Path $PSScriptRoot 'frontend')
try {
    Write-Host 'Installing locked frontend dependencies...'
    npm ci
    if ($LASTEXITCODE -ne 0) { throw 'npm ci failed' }

    Write-Host 'Running frontend tests...'
    npm test
    if ($LASTEXITCODE -ne 0) { throw 'Frontend tests failed' }

    Write-Host 'Building the unsigned Windows NSIS installer...'
    npx tauri build --bundles nsis
    if ($LASTEXITCODE -ne 0) { throw 'Tauri Windows build failed' }
}
finally {
    Pop-Location
}

Write-Host ''
Write-Host 'Build complete. Inspect frontend/src-tauri/target/release/bundle/nsis.'
Write-Host 'The installer is unsigned. Verify its hash and scan it before running.'
