$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Run this script on Windows.' }
if (-not $env:USERNAME) { throw 'Cannot determine current Windows user.' }

$principal = if ($env:USERDOMAIN) { "$env:USERDOMAIN\$env:USERNAME" } else { $env:USERNAME }
$paths = @(
    (Join-Path $env:USERPROFILE '.openjarvis'),
    (Join-Path $env:USERPROFILE '.omniroute')
)
foreach ($path in $paths) {
    if (Test-Path -LiteralPath $path) {
        & icacls $path /inheritance:r /grant:r `
            "$principal`:(OI)(CI)(F)" `
            '*S-1-5-18:(OI)(CI)(F)' `
            '*S-1-5-32-544:(OI)(CI)(F)'
        if ($LASTEXITCODE -ne 0) { throw "Could not protect directory: $path" }
    }
}
foreach ($path in @(
    (Join-Path $env:USERPROFILE '.openjarvis\cloud-keys.env'),
    (Join-Path $env:USERPROFILE '.omniroute\.env')
)) {
    if (Test-Path -LiteralPath $path) {
        & icacls $path /inheritance:r /grant:r `
            "$principal`:(F)" '*S-1-5-18:(F)' '*S-1-5-32-544:(F)'
        if ($LASTEXITCODE -ne 0) { throw "Could not protect secret file: $path" }
    }
}
Write-Host 'Cloud configuration directories and existing secret files are ACL-restricted.'
Write-Host 'This is access control, not encryption. Same-user processes can still read secrets.'
