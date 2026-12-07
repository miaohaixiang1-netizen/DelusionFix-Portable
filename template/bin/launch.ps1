# Starts the game with the program in this folder, in its window, and waits for it to end. Started by
# series-x.cmd (the game sees an Xbox Series X) and series-s.cmd (which passes -SeriesS); both hand on
# -Intro, which keeps the game's intro video.
#
# The game's folder and the options are read from options.ini in the package's folder (options.ps1;
# configure.cmd writes the folder, the output size and the add-ons into it), at each launch. The
# shader cache, the game's saves and settings, and the log stay there too: cache\, data\,
# logs\play.log (written anew at each launch). Nothing is asked and nothing is downloaded here: DLSS's, Streamline's and FSR's
# libraries are configure.cmd's to fetch, and the game starts without those that are not there.
param([switch]$Intro, [switch]$SeriesS)
$ErrorActionPreference = 'Stop'
$bin = $PSScriptRoot
$here = Split-Path -Parent $bin

. (Join-Path $bin 'options.ps1')
. (Join-Path $bin 'libraries.ps1')
$ini = Join-Path $here 'options.ini'
$opt = Read-Options $ini
$owned = @(Get-OwnedAddons $opt['licenses'] $ini)

if (-not $opt['game_dir']) { throw "no game folder in ${ini}: run configure.cmd first" }
$title = Join-Path $opt['game_dir'] 'game_scarlett_master.exe'
if (-not (Test-Path -LiteralPath $title)) { throw "no game at ${title}: run configure.cmd again" }

# Reset launcher-managed switches while preserving user-specified LARP_* overrides (e.g. LARP_PIPELINE_WAIT_MS).
foreach ($managed in 'LARP_CACHE_DIR', 'LARP_DATA_DIR', 'LARP_FRAME_RATE', 'LARP_RESOLUTION', 'LARP_DLSS_PATH', 'LARP_FSR_PATH', 'LARP_OWNED', 'LARP_MNK_BINDINGS') {
    Remove-Item "env:$managed" -ErrorAction SilentlyContinue
}
$env:LARP_CACHE_DIR = Join-Path $here 'cache'
$env:LARP_DATA_DIR = Join-Path $here 'data'
$fpsResolved = Resolve-FrameRate $opt['frame_rate']
$env:LARP_FRAME_RATE = $fpsResolved
if ($opt['warm'] -ne 'all') { $env:LARP_WARM = $opt['warm'] }
# The output size the game renders at; without the variable the game keeps the one its settings hold.
if ($opt['resolution'] -ne 'default') { $env:LARP_RESOLUTION = $opt['resolution'] }
# DLSS's and FSR's libraries, where configure.cmd put them. Streamline's folder is bin\streamline,
# where the program looks for it by itself.
$env:LARP_DLSS_PATH = Join-Path $bin 'dlss'
$env:LARP_FSR_PATH = Join-Path $bin 'fsr'
$absent = @(Get-LibrarySets | Where-Object { @(Get-MissingFiles $bin $_).Count } | ForEach-Object { $_.name })
$runtime = @(Get-RuntimeLibrarySets | ForEach-Object { Get-MissingFiles $bin $_ })
if ($runtime.Count) { Write-Warning "Runtime files missing: $($runtime -join ', '). Run configure.cmd to install them." }
if ($owned.Count) { $env:LARP_OWNED = ($owned | ForEach-Object { $Addons[$_].id }) -join ',' }
# The bundled binding file is a fallback; an existing controls.ini still takes precedence.
$bindings = Join-Path $here 'bindings.ini'
if (Test-Path $bindings) { $env:LARP_MNK_BINDINGS = $bindings }

$logs = Join-Path $here 'logs'
New-Item -ItemType Directory -Force $env:LARP_CACHE_DIR, $env:LARP_DATA_DIR, $logs | Out-Null
$log = Join-Path $logs 'play.log'
Set-Location $here
$args_ = @('run', "`"$title`"", '--execute')
if ($SeriesS) { $args_ += @('--console', 'series-s') }
if ($opt['stream_budget'] -ne 'default') { $args_ += @('--stream-budget', $opt['stream_budget']) }
$args_ += '--'
if (-not $Intro) { $args_ += '-skipToIIS' }
$fpsLabel = if ($opt['frame_rate'] -in '0', 'uncapped', 'unlimited') { 'uncapped (1000 FPS max)' } else { "$($opt['frame_rate']) frames a second" }
Write-Host "game: $title, as an Xbox Series $(if ($SeriesS) { 'S' } else { 'X' })"
Write-Host "options.ini: $fpsLabel, output size $($opt['resolution']), stream budget $($opt['stream_budget']), add-ons owned: $(if ($owned.Count) { $owned -join ', ' } else { 'none' })"
if ($absent.Count) { Write-Host "not in bin\: $($absent -join ', ') (the game runs without; configure.cmd downloads them)" }
Write-Host "log:  $log"
$p = Start-Process -FilePath (Join-Path $bin 'larp.exe') -ArgumentList $args_ -NoNewWindow -PassThru `
    -RedirectStandardOutput $log -RedirectStandardError "$log.err"
$null = $p.Handle
$p.WaitForExit()
Get-Content "$log.err" | Add-Content $log
Remove-Item -LiteralPath "$log.err"
Write-Host "exit $($p.ExitCode)"
exit $p.ExitCode
