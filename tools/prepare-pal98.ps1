$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$inputDir=Join-Path $root 'resources/pal98'
$outputDir=Join-Path $root 'resources/pal98-runtime'
New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
Get-ChildItem -LiteralPath $inputDir -Filter '*.mkf' | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $outputDir -Force }
[Text.Encoding]::RegisterProvider([Text.CodePagesEncodingProvider]::Instance)
$gbk=[Text.Encoding]::GetEncoding(936,[Text.EncoderFallback]::ExceptionFallback,[Text.DecoderFallback]::ExceptionFallback)
function Read-NumberedText($filename) {
    $entries=@{}
    foreach($line in [IO.File]::ReadAllLines((Join-Path $inputDir $filename),[Text.Encoding]::Unicode)) {
        if($line -match '^(\d+):(.*)$') { $entries[[int]$Matches[1]]=$Matches[2] }
    }
    return $entries
}
$messages=Read-NumberedText 'msg_chs.txt'
$words=Read-NumberedText 'word_chs.txt'
$sss=[IO.File]::ReadAllBytes((Join-Path $inputDir 'sss.mkf'))
$chunkCount=[BitConverter]::ToUInt32($sss,0)/4-1
$offsets=@();for($i=0;$i -le $chunkCount;$i++){$offsets += [BitConverter]::ToUInt32($sss,4*$i)}
$messageCount=($offsets[4]-$offsets[3])/4-1
$messageStream=[IO.MemoryStream]::new();$indexStream=[IO.MemoryStream]::new()
for($i=0;$i -lt $messageCount;$i++) {
    $offsetBytes=[BitConverter]::GetBytes([uint32]$messageStream.Length);$indexStream.Write($offsetBytes,0,4)
    $text=if($messages.ContainsKey($i)){$messages[$i]}else{''}
    $bytes=$gbk.GetBytes($text);$messageStream.Write($bytes,0,$bytes.Length)
}
$lastOffset=[BitConverter]::GetBytes([uint32]$messageStream.Length);$indexStream.Write($lastOffset,0,4)
[IO.File]::WriteAllBytes((Join-Path $outputDir 'm.msg'),$messageStream.ToArray())
# Rebuild only the message-offset chunk. Every event/script/map remains byte-identical.
$chunks=@();for($i=0;$i -lt $chunkCount;$i++){if($i -eq 3){$chunks+=,@($indexStream.ToArray())}else{$chunks+=,@($sss[$offsets[$i]..($offsets[$i+1]-1)])}}
$rebuilt=[IO.MemoryStream]::new();$position=4*($chunkCount+1)
foreach($chunk in $chunks){$b=[BitConverter]::GetBytes([uint32]$position);$rebuilt.Write($b,0,4);$position+=$chunk.Count}
$b=[BitConverter]::GetBytes([uint32]$position);$rebuilt.Write($b,0,4)
foreach($chunk in $chunks){$b=[byte[]]$chunk;$rebuilt.Write($b,0,$b.Length)}
[IO.File]::WriteAllBytes((Join-Path $outputDir 'sss.mkf'),$rebuilt.ToArray())
$wordStream=[IO.MemoryStream]::new();$maxWord=($words.Keys|Measure-Object -Maximum).Maximum
for($i=0;$i -le $maxWord;$i++) {
    $text=if($words.ContainsKey($i)){$words[$i]}else{''};$bytes=$gbk.GetBytes($text)
    if($bytes.Length -gt 10){throw "Word $i exceeds 10-byte slot"}
    $slot=[byte[]]::new(10);for($j=0;$j -lt 10;$j++){$slot[$j]=32};[Array]::Copy($bytes,$slot,$bytes.Length);$wordStream.Write($slot,0,10)
}
[IO.File]::WriteAllBytes((Join-Path $outputDir 'word.dat'),$wordStream.ToArray())
[IO.File]::WriteAllText((Join-Path $outputDir 'sdlpal.cfg'),"LaunchSetting=0`nEnableAviPlay=0`nMusic=RIX`nKeepAspectRatio=1`n",[Text.UTF8Encoding]::new($false))
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zipPath=Join-Path $root 'resources/pal98-runtime.zip'
if(Test-Path -LiteralPath $zipPath){throw 'Runtime ZIP already exists; preserve existing artifact and choose a new output name.'}
[IO.Compression.ZipFile]::CreateFromDirectory($outputDir,$zipPath)
Write-Output "Prepared $messageCount messages and $($maxWord+1) words. Output: $zipPath"
