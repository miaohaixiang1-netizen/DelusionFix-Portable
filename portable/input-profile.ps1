param([ValidateSet('gta5','controller','current')][string]$Mode)
$ErrorActionPreference='Stop'
$file=Join-Path $PSScriptRoot 'input-profile.txt'
$old=if(Test-Path -LiteralPath $file -PathType Leaf){(Get-Content -LiteralPath $file -TotalCount 1).Trim()}else{'controller'}
if(!$Mode){
 Write-Host ('当前：'+$(if($old -eq 'gta5'){'GTA5 键鼠'}elseif($old -eq 'custom'){'自定义键鼠'}else{'初始手柄'}))
 Write-Host '1. 改为 GTA5 键鼠'
 Write-Host '2. 恢复初始手柄'
 Write-Host '0. 取消'
 $Mode=switch(Read-Host '请选择'){
 '1'{'gta5'}
 '2'{'controller'}
 default{return}
 }
}
if($Mode -eq 'current'){Write-Output $old;return}
if($Mode -ne $old){
 $stage=$file+'.'+[Guid]::NewGuid().ToString('N')+'.tmp'
 [IO.File]::WriteAllText($stage,$Mode,[Text.Encoding]::ASCII)
 if(Test-Path -LiteralPath $file -PathType Leaf){$backup=$stage+'.bak';[IO.File]::Replace($stage,$file,$backup,$false);Remove-Item -LiteralPath $backup}else{[IO.File]::Move($stage,$file)}
}
if($Mode -eq 'gta5'){
 Write-Host '已设为 GTA5 键鼠，下次正常启动生效，不自动开游戏。'
 Write-Host 'WASD 移动 / 鼠标看向 / 左右键 RT、LT / F 对应 Y / Q 对应 RB / Tab 对应 LB'
 Write-Host 'Shift 冲刺 / 空格对应 X / R 对应 B / Ctrl 对应按下左摇杆'
 Write-Host '同一个手柄按键在步行、载具中的效果不同；游戏内提示仍可能是 Xbox 图标。'
}else{ Write-Host '已恢复初始手柄，下次正常启动生效。' }
