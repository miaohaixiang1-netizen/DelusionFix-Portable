Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()
$path=Join-Path $PSScriptRoot 'caption-layout.json'
$default='{"offset_ms":500,"radio":{"x":0.02,"y":0.38,"width":0.33,"size":26,"align":"left"},"npc":{"x":0.65,"y":0.55,"width":0.33,"size":26,"align":"center"},"police":{"x":0.65,"y":0.16,"width":0.33,"size":26,"align":"center"}}'
try { if (Test-Path -LiteralPath $path) { $script:data=Get-Content -LiteralPath $path -Encoding UTF8 -Raw | ConvertFrom-Json } else { $script:data=$default | ConvertFrom-Json } } catch { $script:data=$default | ConvertFrom-Json }
foreach($lane in @('radio','npc','police')) { if(-not $script:data.$lane.PSObject.Properties['color']) { $script:data.$lane | Add-Member -NotePropertyName color -NotePropertyValue '#F7F7F7' } }
$form=New-Object Windows.Forms.Form
$form.Text='字幕设置'; $form.ClientSize=New-Object Drawing.Size(900,600); $form.StartPosition='CenterScreen'
$tip=New-Object Windows.Forms.Label; $tip.Text='拖动预览中的字幕框调整位置；选择频道后可修改大小、宽度和文字对齐。保存后游戏中自动生效。'; $tip.SetBounds(16,12,870,28); $form.Controls.Add($tip)
$panel=New-Object Windows.Forms.Panel; $panel.BackColor=[Drawing.Color]::FromArgb(35,40,48); $panel.SetBounds(16,48,864,420); $form.Controls.Add($panel)
$script:boxes=@{}; $script:selected='radio'; $script:drag=$null; $script:updating=$false
$names=@{radio='电台 / 歌词';npc='路人';police='警用'}
function Update-Box($lane) { $v=$script:data.$lane; $box=$script:boxes[$lane]; $box.SetBounds([int]($v.x*$panel.ClientSize.Width),[int]($v.y*$panel.ClientSize.Height),[int]($v.width*$panel.ClientSize.Width),54); $box.Text=$names[$lane]+" 字幕预览"; try { $box.ForeColor=[Drawing.ColorTranslator]::FromHtml($v.color) } catch { $box.ForeColor=[Drawing.Color]::White }; $box.TextAlign=switch($v.align){'left'{[Drawing.ContentAlignment]::MiddleLeft}'right'{[Drawing.ContentAlignment]::MiddleRight}default{[Drawing.ContentAlignment]::MiddleCenter}} }
foreach($lane in @('radio','npc','police')) { $box=New-Object Windows.Forms.Label; $box.Tag=$lane; $box.ForeColor=[Drawing.Color]::White; $box.BackColor=[Drawing.Color]::FromArgb(75,85,99); $box.BorderStyle='FixedSingle'; $box.Cursor=[Windows.Forms.Cursors]::SizeAll; $box.AutoEllipsis=$true; $script:boxes[$lane]=$box; $panel.Controls.Add($box); Update-Box $lane; $box.Add_MouseDown({param($sender,$e) if($e.Button -eq 'Left'){ $script:selected=[string]$sender.Tag; $select.SelectedItem=$script:selected; $script:drag=New-Object Drawing.Point($e.X,$e.Y); $sender.BringToFront() }}); $box.Add_MouseMove({param($sender,$e) if($null -ne $script:drag -and $e.Button -eq 'Left'){ $x=[Math]::Max(0,[Math]::Min($panel.Width-$sender.Width,$sender.Left+$e.X-$script:drag.X)); $y=[Math]::Max(0,[Math]::Min($panel.Height-$sender.Height,$sender.Top+$e.Y-$script:drag.Y)); $sender.Left=$x; $sender.Top=$y; $lane=[string]$sender.Tag; $script:data.$lane.x=[Math]::Round($x/$panel.Width,4); $script:data.$lane.y=[Math]::Round($y/$panel.Height,4) }}); $box.Add_MouseUp({$script:drag=$null}) }
function Label($text,$x,$y,$width) { $l=New-Object Windows.Forms.Label; $l.Text=$text; $l.SetBounds($x,$y,$width,24); $form.Controls.Add($l) }
Label '频道' 18 482 45
$select=New-Object Windows.Forms.ComboBox; $select.DropDownStyle='DropDownList'; [void]$select.Items.AddRange(@('radio','npc','police')); $select.SetBounds(65,478,100,28); $form.Controls.Add($select)
Label '字体大小' 180 482 70
$size=New-Object Windows.Forms.NumericUpDown; $size.Minimum=12; $size.Maximum=64; $size.SetBounds(250,478,60,28); $form.Controls.Add($size)
Label '宽度 %' 325 482 60
$width=New-Object Windows.Forms.NumericUpDown; $width.Minimum=10; $width.Maximum=90; $width.SetBounds(385,478,60,28); $form.Controls.Add($width)
Label '对齐' 465 482 45
$align=New-Object Windows.Forms.ComboBox; $align.DropDownStyle='DropDownList'; [void]$align.Items.AddRange(@('left','center','right')); $align.SetBounds(510,478,95,28); $form.Controls.Add($align)
$colorButton=New-Object Windows.Forms.Button; $colorButton.Text='选择字幕颜色'; $colorButton.SetBounds(625,475,135,32); $form.Controls.Add($colorButton)
$colorButton.Add_Click({ $dialog=New-Object Windows.Forms.ColorDialog; $dialog.FullOpen=$true; try { $dialog.Color=[Drawing.ColorTranslator]::FromHtml($script:data.($script:selected).color) } catch {}; if($dialog.ShowDialog() -eq [Windows.Forms.DialogResult]::OK) { $c=$dialog.Color; $script:data.($script:selected).color=('#{0:X2}{1:X2}{2:X2}' -f $c.R,$c.G,$c.B); Update-Box $script:selected }; $dialog.Dispose() })
Label '字幕提前毫秒' 18 530 170
$offset=New-Object Windows.Forms.NumericUpDown; $offset.Minimum=-5000; $offset.Maximum=5000; $offset.Increment=100; $offset.Value=[Math]::Max(-5000,[Math]::Min(5000,[int]$script:data.offset_ms)); $offset.SetBounds(190,526,85,28); $form.Controls.Add($offset)
$save=New-Object Windows.Forms.Button; $save.Text='保存并应用'; $save.SetBounds(700,520,180,38); $form.Controls.Add($save)
$select.Add_SelectedIndexChanged({ $script:selected=[string]$select.SelectedItem; $script:updating=$true; $v=$script:data.($script:selected); $size.Value=[Math]::Max(12,[Math]::Min(64,[int]$v.size)); $width.Value=[Math]::Max(10,[Math]::Min(90,[int]($v.width*100))); $align.SelectedItem=[string]$v.align; $script:updating=$false })
$size.Add_ValueChanged({if(-not $script:updating){$script:data.($script:selected).size=[int]$size.Value}})
$width.Add_ValueChanged({if(-not $script:updating){$script:data.($script:selected).width=[double]$width.Value/100; Update-Box $script:selected}})
$align.Add_SelectedIndexChanged({if(-not $script:updating -and $align.SelectedItem){$script:data.($script:selected).align=[string]$align.SelectedItem; Update-Box $script:selected}})
$save.Add_Click({$script:data.offset_ms=[int]$offset.Value; [IO.File]::WriteAllText($path,($script:data | ConvertTo-Json -Depth 5),[Text.UTF8Encoding]::new($false)); $form.Close()})
$select.SelectedItem='radio'
[void]$form.ShowDialog()