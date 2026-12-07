param([switch]$Configure, [switch]$SeriesX, [switch]$Check, [switch]$CheckInput, [switch]$ToolboxOwned)
if($ToolboxOwned -and [Console]::In.ReadLine() -ne "LARP_TOOLBOX_OWNED"){throw "Toolbox session was not attached."}
# The WinForms toolbox reads both redirected child streams as UTF-8.
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$OutputEncoding=[Console]::OutputEncoding
$ErrorActionPreference='Stop'
$homeDir=$PSScriptRoot
function Set-InputProfileEnvironment {
 $profileFile=Join-Path $homeDir 'input-profile.txt'
 if(!(Test-Path -LiteralPath $profileFile -PathType Leaf)){return}
 $profile=(Get-Content -LiteralPath $profileFile -TotalCount 1).Trim()
 if($profile -notin 'gta5','controller','custom'){throw '键鼠配置无效，请在 LARP 便携工具箱里重新选择。'}
 if($profile -eq 'controller'){$env:LARP_CONTROLS='pad';$env:LARP_PROMPTS='xbox';return}
 $env:LARP_CONTROLS='mnk'
 $env:LARP_PROMPTS='keys'
 if($profile -eq 'gta5'){$env:LARP_INPUT_PROFILE='gta5';return}
 $file=Join-Path $homeDir 'controls.custom.ini'
 if(!(Test-Path -LiteralPath $file -PathType Leaf)){throw '自定义键位文件不存在，请在工具箱重新保存。'}
 $env:LARP_CONTROLS_INI=$file
}
if($CheckInput){
 foreach($name in 'LARP_INPUT_PROFILE','LARP_CONTROLS','LARP_PROMPTS','LARP_CONTROLS_INI'){
  Remove-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue
 }
 Set-InputProfileEnvironment
 [pscustomobject]@{profile=$env:LARP_INPUT_PROFILE;controls=$env:LARP_CONTROLS;prompts=$env:LARP_PROMPTS;file=$env:LARP_CONTROLS_INI} | ConvertTo-Json -Compress
 return
}

$gameFile=Join-Path $homeDir 'game-dir.txt'
function TitlePath([string]$g){Join-Path $g 'game_scarlett_master.exe'}
if($Configure -or !(Test-Path -LiteralPath $gameFile)){
 if($Check){throw '尚未设置游戏目录。'}
 $g=(Read-Host '粘贴游戏文件夹路径（含 game_scarlett_master.exe）').Trim().Trim('"')
 if(!$g -or !(Test-Path -LiteralPath (TitlePath $g) -PathType Leaf)){throw '选错目录：没有找到 game_scarlett_master.exe。'}
 $resolved=(Resolve-Path -LiteralPath $g).ProviderPath
 [IO.File]::WriteAllText($gameFile,$resolved,[Text.UTF8Encoding]::new($true))
 if($Configure){Write-Host '已保存游戏目录。';return}
}
$game=(Get-Content -LiteralPath $gameFile -TotalCount 1).Trim()
$title=TitlePath $game
if(!(Test-Path -LiteralPath $title -PathType Leaf)){throw '游戏目录无效，请重新运行「设置游戏目录」。'}
$bin=Join-Path $homeDir 'bin'
$exe=Join-Path $bin 'larp.exe'
$pending=Join-Path $bin 'larp.next.exe'
$hashfile=Join-Path $bin 'larp.next.sha256'
if(!$Check -and (Test-Path -LiteralPath $pending -PathType Leaf)){
 if(Get-Process larp -ErrorAction SilentlyContinue){throw '请先退出当前 LARP，再启动以应用更新。'}
 $expected=(Get-Content -LiteralPath $hashfile -TotalCount 1).Trim()
 if($expected -notmatch '^[0-9A-Fa-f]{64}$' -or (Get-FileHash -LiteralPath $pending -Algorithm SHA256).Hash -ne $expected){throw '待更新程序校验不一致，未替换。'}
 $rollback=Join-Path $bin ('larp.before-'+[Guid]::NewGuid().ToString('N')+'.bak')
 [IO.File]::Replace($pending,$exe,$rollback,$false)
 Remove-Item -LiteralPath $hashfile
 Write-Host '已应用新版 LARP。'
}
if(!(Test-Path -LiteralPath $exe -PathType Leaf)){throw '未找到 LARP\bin\larp.exe，请完整解压。'}
if(!(Test-Path -LiteralPath (Join-Path $bin 'D3D12\D3D12Core.dll') -PathType Leaf) -or !(Test-Path -LiteralPath (Join-Path $bin 'SDL3.dll') -PathType Leaf)){throw '运行库 DLL 不全，请在「LARP 便携工具箱」点「补运行库 DLL」。'}
if($Check){Write-Host '启动文件、游戏路径和必需运行库校验通过（未运行游戏）。';return}
if(Get-Process larp -ErrorAction SilentlyContinue){throw '已有 LARP 在运行，请先退出。'}
$opt=@{frame_rate='default';stream_budget='default'}
foreach($line in Get-Content -LiteralPath (Join-Path $homeDir 'options.ini') -Encoding UTF8){
 $v=($line -replace '[;#].*$','').Trim()
 if(!$v){continue}
 if($v -notmatch '^(frame_rate|stream_budget)\s*=\s*([a-z0-9]+)$'){throw "无法识别的选项：$v"}
 $opt[$Matches[1]]=$Matches[2]
}
if($opt.frame_rate -notin 'default','30','40','60'){throw 'frame_rate 仅支持 default/30/40/60。'}
if($opt.stream_budget -notmatch '^(default|[1-9][0-9]{0,6})$'){throw 'stream_budget 仅支持 default 或 MB 整数。'}
Get-ChildItem Env:LARP_* | ForEach-Object { Remove-Item -LiteralPath "Env:$($_.Name)" }
# Keep F1 borderless under DWM composition so the F6 desktop overlay can draw over it.
$env:LARP_BORDERLESS_COMPOSED='1'
Set-InputProfileEnvironment
$env:LARP_CACHE_DIR=Join-Path $homeDir 'cache'
$env:LARP_DATA_DIR=Join-Path $homeDir 'data'
$env:LARP_DLSS_PATH=Join-Path $bin 'dlss'
$env:LARP_FSR_PATH=Join-Path $bin 'fsr'
if(!$SeriesX){$env:LARP_RESOLUTION='1920x1080'}
& (Join-Path $homeDir 'framegen-profile.ps1') -Apply
if($opt.frame_rate -ne 'default'){$env:LARP_FRAME_RATE=$opt.frame_rate}
$logs=Join-Path $homeDir 'logs'
New-Item -ItemType Directory -Force $env:LARP_CACHE_DIR,$env:LARP_DATA_DIR,$logs | Out-Null
$argv=@('run',('"'+$title+'"'),'--execute')
if(!$SeriesX){$argv+=@('--console','series-s')}
if($opt.stream_budget -ne 'default'){$argv+=@('--stream-budget',$opt.stream_budget)}
$argv+=@('--','-skipToIIS')
# Only claim native F1/F6 when the installed EXE matches the local HUD build.
$nativeHud=$false
try{
 $nativeHud=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -in @('CA778198C8B1C3F764C9607558C8DD79CA7DC592EBD3C8CBBA45D4DC88C9B111','915E094ABA3DF87409DB72E982FA9174D62103D392601E5053B107D44FEAD8EE')
}catch{}
# Let the personal overlay own F1/F6; never activate both hotkey handlers.
$hud=Join-Path $homeDir 'hud.py'
$personalHud = (Test-Path -LiteralPath $hud -PathType Leaf) -and
 (Test-Path -LiteralPath (Join-Path $homeDir 'portable_hotkeys.py') -PathType Leaf) -and
 (Test-Path -LiteralPath (Join-Path $homeDir 'python\python.exe') -PathType Leaf)
if($personalHud){$env:LARP_PERSONAL_HUD='1'}
elseif($nativeHud){$env:LARP_NATIVE_HUD_KEYS='1'}
$p=Start-Process -FilePath $exe -ArgumentList $argv -WorkingDirectory $homeDir -PassThru -NoNewWindow -RedirectStandardOutput (Join-Path $logs 'play.log') -RedirectStandardError (Join-Path $logs 'play.log.err')
$null=$p.Handle
if($personalHud){
 try {
  $logForHud=Join-Path $logs 'play.log.err'
  $hudArgs=@(('"'+$hud+'"'),('"'+$logForHud+'"'),([string]$p.Id),'--exit-with-game')
  Start-Process -FilePath "$homeDir\python\python.exe" -ArgumentList $hudArgs -WorkingDirectory $homeDir -WindowStyle Hidden -RedirectStandardError (Join-Path $logs 'hud-error.log') -RedirectStandardOutput (Join-Path $logs 'hud-output.log') | Out-Null
 } catch { Write-Warning '性能 HUD 未能启动；仍可按 F9 使用性能面板。' }
}
$radio=Join-Path $homeDir 'RadioSub'
if(Test-Path -LiteralPath "$radio\radio.py" -PathType Leaf){
 try{Start-Process -FilePath "$homeDir\python\pythonw.exe" -ArgumentList @(('"'+"$radio\radio.py"+'"'),([string]$p.Id)) -WorkingDirectory $radio -WindowStyle Hidden | Out-Null}catch{Write-Warning '字幕未启动，游戏照常运行。'}
}
Write-Host 'F1 全屏 | F2 字幕设置 | F4 Ghost 修改器 | F5 字幕开关 | F6 性能 HUD'
Write-Host 'F7 切换第一/第三人称 | F8 键位提示（GTA5 键鼠模式）'
if($personalHud){Write-Host 'F6 自定义性能 HUD | F9 LARP 自带面板 | F10 游戏设置'}elseif($nativeHud){Write-Host 'F6 / F9 LARP 自带面板 | F10 游戏设置'}else{Write-Host 'F9 LARP 自带面板 | F10 游戏设置'}
$p.WaitForExit()
$code=$p.ExitCode
try{
 . (Join-Path $homeDir 'crash-report.ps1')
 $lang=Join-Path $homeDir 'toolbox-language.txt'
 $english=(Test-Path -LiteralPath $lang -PathType Leaf) -and ((Get-Content -LiteralPath $lang -TotalCount 1).Trim() -eq 'en')
 Write-LarpExitReport -Code $code -LogDirectory $logs -English:$english
}catch{
 Write-Host "Game exited ($code). Logs: DelusionFix\logs\play.log.err and play.log"
}
exit $code
