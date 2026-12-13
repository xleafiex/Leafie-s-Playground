param([Parameter(Mandatory=$true)][string]$EngineDirectory)
$ErrorActionPreference = 'Stop'
$src = Join-Path $env:USERPROFILE 'Downloads\Aviators - Imagine.mp3'
if (!(Test-Path -LiteralPath $src -PathType Leaf)) {throw 'Expected Aviators - Imagine.mp3 in Downloads.'}
if (!(Test-Path -LiteralPath $EngineDirectory -PathType Container)) {throw 'Choose the existing folder containing the game engine.'}
$folder = Join-Path $EngineDirectory 'pause'
$to = Join-Path $folder 'Imagine.mp3'
if (Test-Path -LiteralPath $to) {
    if ((Get-FileHash -LiteralPath $src).Hash -eq (Get-FileHash -LiteralPath $to).Hash) {return}
    throw 'Different pause music already present. Not replacing it.'
}
New-Item -ItemType Directory -Force -Path $folder | Out-Null
[IO.File]::Copy($src,$to,$false)
if ((Get-FileHash -LiteralPath $src).Hash -ne (Get-FileHash -LiteralPath $to).Hash) {throw 'File integrity mismatch.'}
