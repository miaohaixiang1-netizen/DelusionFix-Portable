# Builds DelusionFix (larp.exe, replacement DXIL shaders, and LarpGpuFixer.exe)
# from source and stages a ready-to-run folder in .\dist (or -OutDir) using .\template
# without requiring a separate release.zip download.
param(
    [string]$OutDir = "$PSScriptRoot\dist",
    [switch]$SkipGpuFixer,
    [switch]$NativeCpu
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$src = Join-Path $root 'larp-src'
$tpl = Join-Path $root 'template'
$bin = Join-Path $OutDir 'bin'
$cargoConfig = @()
if ($NativeCpu) {
    $cargoConfig = @('--config', "build.rustflags=['-C','target-cpu=native']")
}

Write-Host '=== Building larp.exe + replacement shaders ==='
Push-Location $src
try {
    cargo @cargoConfig build --locked --release -p larp
    if ($LASTEXITCODE -ne 0) { throw "cargo build -p larp failed ($LASTEXITCODE)" }
} finally {
    Pop-Location
}

if (-not $SkipGpuFixer) {
    $fixerDir = Join-Path $root 'larp-gpu-fixer'
    if (Test-Path (Join-Path $fixerDir 'Cargo.toml')) {
        Write-Host '=== Building LarpGpuFixer.exe ==='
        Push-Location $fixerDir
        try {
            cargo @cargoConfig build --locked --release
            if ($LASTEXITCODE -ne 0) { throw "cargo build larp-gpu-fixer failed ($LASTEXITCODE)" }
        } finally {
            Pop-Location
        }
    }
}

Write-Host "=== Staging runnable folder in $OutDir ==="
New-Item -ItemType Directory -Force $OutDir, $bin | Out-Null

# Stage wrapper scripts & templates without clobbering user's existing options.ini / bindings.ini
foreach ($f in 'configure.cmd', 'series-s.cmd', 'series-x.cmd') {
    Copy-Item -LiteralPath (Join-Path $tpl $f) -Destination (Join-Path $OutDir $f) -Force
}
foreach ($f in 'options.ini', 'bindings.ini') {
    $dst = Join-Path $OutDir $f
    if (-not (Test-Path -LiteralPath $dst)) {
        Copy-Item -LiteralPath (Join-Path $tpl $f) -Destination $dst
    }
}
New-Item -ItemType Directory -Force $bin | Out-Null
Get-ChildItem -LiteralPath (Join-Path $tpl 'bin') -File | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $bin $_.Name) -Force
}

$larpExe = Join-Path $src 'target\release\larp.exe'
Copy-Item -LiteralPath $larpExe -Destination (Join-Path $bin 'larp.exe') -Force

$fixerExe = Join-Path $root 'larp-gpu-fixer\target\release\larp-gpu-fixer.exe'
if (Test-Path -LiteralPath $fixerExe) {
    Copy-Item -LiteralPath $fixerExe -Destination (Join-Path $OutDir 'LarpGpuFixer.exe') -Force
}

$shaderSrc = Join-Path $src 'target\shader-replace'
if (Test-Path -LiteralPath $shaderSrc) {
    $shaderDst = Join-Path $bin 'shader-replace'
    if (Test-Path -LiteralPath $shaderDst) { Remove-Item -LiteralPath $shaderDst -Recurse -Force }
    Copy-Item -LiteralPath $shaderSrc -Destination $shaderDst -Recurse -Force
}

Copy-Item -LiteralPath (Join-Path $src 'LICENSE') -Destination (Join-Path $OutDir 'LICENSE') -Force
$stamp = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
$cpu = if ($NativeCpu) { 'native (build machine instruction set)' } else { 'portable' }
@("DelusionFix (larp.exe) built locally from source on $stamp", "CPU code generation: $cpu") |
    Set-Content -LiteralPath (Join-Path $OutDir 'BUILD.txt') -Encoding UTF8

Write-Host ''
Write-Host "Staged ready-to-run build at: $OutDir"
Write-Host 'Next steps:'
Write-Host "  1. Run $(Join-Path $OutDir 'configure.cmd') to set your game folder and download DLSS/FSR/Streamline"
Write-Host "  2. Launch with $(Join-Path $OutDir 'series-x.cmd') or $(Join-Path $OutDir 'series-s.cmd')"
