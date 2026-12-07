param([switch]$Status)
$ErrorActionPreference = 'Stop'
$exe = Join-Path $PSScriptRoot 'bin\larp.exe'
if (!(Test-Path -LiteralPath $exe -PathType Leaf)) { throw '找不到 LARP\bin\larp.exe，请完整解压。' }
function Show-Profile {
    & $exe nv-profile --lang zh-CN
    if ($LASTEXITCODE -ne 0) { throw '无法读取 NVIDIA 配置；不会进行修改。' }
}
Show-Profile
if ($Status) { return }
Write-Host ''
Write-Host '仅修改 NVIDIA 驱动的 larp.exe 着色器堆，不修改全局设置。'
Write-Host '同台电脑上其他同名 larp.exe 也可能共用这个设置。'
Write-Host '1. 设置为 1024 MiB（8 GB 显存可先试这个）'
Write-Host '2. 设置为 2048 MiB'
Write-Host '3. 删除 Larp (shader heap) 专用配置，恢复驱动默认继承'
Write-Host '回车退出，不修改。'
$choice = Read-Host '请选择'
$argsList = switch ($choice) {
    '1' { @('nv-profile','--mb','1024','--lang','zh-CN') }
    '2' { @('nv-profile','--mb','2048','--lang','zh-CN') }
    '3' { @('nv-profile','--remove','--lang','zh-CN') }
    default { return }
}
if (!$argsList) { return }
if (Get-Process larp,game_scarlett_master -ErrorAction SilentlyContinue) { throw '请先退出游戏和预热，再运行此工具。' }
$ok = Read-Host '输入 YES 确认修改驱动配置'
if ($ok -cne 'YES') { return }
try {
    $proc = Start-Process -FilePath $exe -ArgumentList $argsList -Verb RunAs -WindowStyle Hidden -PassThru -Wait
} catch {
    throw '未完成修改：提升管理员权限被取消或启动失败。'
}
if ($proc.ExitCode -ne 0) { throw "NVIDIA 工具未成功完成，退出码 $($proc.ExitCode)。没有确认成功。" }
Write-Host '修改后的读取结果：'
Show-Profile