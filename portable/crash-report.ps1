# Summarize only this launch's logs and leave the original exit status intact.
function Write-LarpExitReport {
    param([Parameter(Mandatory)][int]$Code, [Parameter(Mandatory)][string]$LogDirectory,
          [switch]$English, [switch]$NoSave)
    if($Code -eq 0) {
        if($English){Write-Host 'Game exited normally (0).'}
        else{Write-Host '游戏正常退出（状态码 0）。'}
        return
    }
    $raw=[BitConverter]::ToUInt32([BitConverter]::GetBytes($Code),0)
    $hex='0x{0:X8}' -f $raw
    $lines=[Collections.Generic.List[string]]::new()
    if($English){$lines.Add("Game exited unexpectedly: $Code ($hex).")}
    else{$lines.Add("游戏异常退出：$Code（$hex）。")}
    $top='(?i)panic|panicked|unhandled|access violation|device[_ ](?:removed|hung|lost)|0x887a[0-9a-f]{4}|out of (?:video )?memory|fatal|failed to initialise|failed to initialize|swap chain.*fail(ed|ure)|device removal'
    $severity='(?i)(?:^|\s)(ERROR|FATAL)(?:\s|:|$)|^error:'
    $candidates=[Collections.Generic.List[object]]::new()
    foreach($filename in 'play.log.err','play.log'){
        $path=Join-Path $LogDirectory $filename
        if(!(Test-Path -LiteralPath $path -PathType Leaf)){continue}
        try{$tail=@(Get-Content -LiteralPath $path -Encoding UTF8 -Tail 280 -ErrorAction Stop)}catch{continue}
        $tail=@($tail | ForEach-Object {
            $row=$_ -replace '\x1b\[[0-?]*[ -/]*[@-~]','' -replace '[\x00-\x1f]',' '
            $row=$row.Trim()
            if($row.Length -gt 520){$row=$row.Substring(0,520)+'…'}
            if($row){$row}
        })
        foreach($line in $tail){
            $priority=if($line -match $top){2}elseif($line -match $severity){1}else{0}
            if($priority){$candidates.Add([pscustomobject]@{Priority=$priority;File=$filename;Line=$line})}
        }
    }
    $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    $n=0
    foreach($priority in 2,1){
        for($i=$candidates.Count-1;$i -ge 0 -and $n -lt 10;$i--){
            $item=$candidates[$i]
            if($item.Priority -ne $priority -or !$seen.Add($item.Line)){continue}
            $lines.Add("[$($item.File)] $($item.Line)")
            $n++
        }
    }
    if(!$n){
        if($English){$lines.Add('No explicit error found in the last part of this run. See the full logs.')}
        else{$lines.Add('本次日志末尾未找到明确的错误。详情见完整日志。')}
    }
    if($English){$lines.Add('Full logs: LARP\logs\play.log.err and play.log')}
    else{$lines.Add('完整日志：LARP\logs\play.log.err 和 play.log')}
    foreach($line in $lines){Write-Host $line}
    if(!$NoSave){
        try{[IO.File]::WriteAllLines((Join-Path $LogDirectory 'last-crash.txt'),$lines,[Text.UTF8Encoding]::new($false))}
        catch{}
    }
}