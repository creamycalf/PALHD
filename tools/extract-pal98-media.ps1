$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$mediaRoot = [IO.Path]::GetFullPath((Join-Path (Split-Path $PSScriptRoot -Parent) 'resources\pal98'))
$mediaZip = [IO.Compression.ZipFile]::OpenRead('D:\Game\app\仙剑98柔情版.apk')
$mediaManifest = @()
try {
    foreach ($mediaIndex in 1..6) {
        $mediaName = "$mediaIndex.avi"
        $mediaEntry = $mediaZip.GetEntry("assets/$mediaName")
        if (-not $mediaEntry) { throw "Missing original movie: $mediaName" }
        $mediaDest = [IO.Path]::GetFullPath((Join-Path $mediaRoot $mediaName))
        if (-not $mediaDest.StartsWith($mediaRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe destination' }
        if (-not (Test-Path -LiteralPath $mediaDest)) { [IO.Compression.ZipFileExtensions]::ExtractToFile($mediaEntry, $mediaDest, $false) }
        $mediaFile = Get-Item -LiteralPath $mediaDest
        if ($mediaFile.Length -ne $mediaEntry.Length) { throw "Size mismatch: $mediaName" }
        $mediaManifest += @{file=$mediaName;bytes=$mediaFile.Length;sha256=(Get-FileHash -LiteralPath $mediaDest -Algorithm SHA256).Hash;source="assets/$mediaName"}
    }
} finally { $mediaZip.Dispose() }
$mediaManifest | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $mediaRoot 'movies-manifest.json') -Encoding utf8
Write-Output 'Extracted and hashed all six original AVI movies. Browser demo ZIP is unchanged.'
