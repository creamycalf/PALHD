$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$workspace = Split-Path $PSScriptRoot -Parent
$dest = Join-Path $workspace 'resources'
New-Item -ItemType Directory -Path $dest -Force | Out-Null
function Export-Selected($archivePath, $targetName, $prefix, $pattern) {
    $target = [IO.Path]::GetFullPath((Join-Path $dest $targetName))
    New-Item -ItemType Directory -Path $target -Force | Out-Null
    $archive = [IO.Compression.ZipFile]::OpenRead($archivePath)
    try {
        $inventory = @($archive.Entries | ForEach-Object { @{path=$_.FullName;bytes=$_.Length} })
        $inventory | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $dest ($targetName+'-inventory.json')) -Encoding utf8
        $count=0
        foreach($entry in $archive.Entries) {
            if (!$entry.FullName.StartsWith($prefix) -or !$entry.Name -or $entry.FullName -notmatch $pattern) { continue }
            $relative = $entry.FullName.Substring($prefix.Length).ToLowerInvariant()
            $output = [IO.Path]::GetFullPath((Join-Path $target $relative))
            if (!$output.StartsWith($target+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe archive member' }
            New-Item -ItemType Directory -Path (Split-Path $output -Parent) -Force | Out-Null
            if (!(Test-Path -LiteralPath $output)) { [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$output,$false) }
            $count++
        }
        Write-Output "$targetName : $count selected resources"
    } finally { $archive.Dispose() }
}
Export-Selected 'D:\Game\app\仙剑98柔情版.apk' 'pal98' 'assets/' '\.(mkf|zip|txt|mid)$'
Export-Selected 'D:\Game\app\新仙剑奇侠传.zip' 'newpal' 'XXJQXZ/' '\.(tsw|act|dat|map|smp|lmf)$'
