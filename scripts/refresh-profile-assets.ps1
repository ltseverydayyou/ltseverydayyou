Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
& python (Join-Path $PSScriptRoot "refresh_profile.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
