param([switch]$Apply, [string]$ProfilePath=(Join-Path $PSScriptRoot 'framegen-profile.txt'))
$ErrorActionPreference='Stop'
if ($Apply) {
    if (!(Test-Path -LiteralPath $ProfilePath -PathType Leaf)) { return }
    switch ((Get-Content -LiteralPath $ProfilePath -TotalCount 1).Trim()) {
        'dlss2' {$env:LARP_UPSCALER='dlss';$env:LARP_FRAME_GENERATOR='dlss';$env:LARP_FRAME_GENERATION='2x'}
        'fsr2' {$env:LARP_UPSCALER='fsr';$env:LARP_FRAME_GENERATOR='fsr';$env:LARP_FRAME_GENERATION='2x'}
        'mvfg3' {$env:LARP_UPSCALER='fsr';$env:LARP_FRAME_GENERATOR='mvfg';$env:LARP_FRAME_GENERATION='3x'}
        'off' {$env:LARP_FRAME_GENERATION='off'}
        'default' {}
        default { Write-Warning '帧生成预设不认识；按 F10 的设置启动。' }
    }
    return
}
Write-Host 'LARP 内置帧生成：不安装额外组件，不修改驱动。'
Write-Host '1. DLSS 2 倍（需显卡和驱动支持）'
Write-Host '2. FSR 2 倍（DLSS 插帧不可用时可先试）'
Write-Host '3. MVFG 3 倍（实验档，搭配 FSR 超分）'
Write-Host '4. 关闭帧生成'
Write-Host '5. 取消启动预设，让 F10 设置接管'
Write-Host '回车退出，不修改。'
$mode = switch (Read-Host '请选择') {
    '1' {'dlss2'} '2' {'fsr2'} '3' {'mvfg3'} '4' {'off'} '5' {'default'} default {''}
}
if (!$mode) { return }
[IO.File]::WriteAllText($ProfilePath,$mode+[Environment]::NewLine,[Text.ASCIIEncoding]::new())
Write-Host '已保存，仅在下次启动时生效，不会自动启动游戏。'