param([switch]$Extend)
$ErrorActionPreference = 'Stop'
$offset = if ($Extend) { 100 } else { 0 }
$limit = if ($Extend) { 16 } else { 8 }
$folder = Join-Path $PSScriptRoot '../datasets/raw/phase99'
New-Item -ItemType Directory -Force -Path $folder | Out-Null
$rows = (Invoke-RestMethod -Uri "https://datasets-server.huggingface.co/rows?dataset=ComplexDataLab%2FOpenFake&config=core&split=validation&offset=$offset&length=100" -TimeoutSec 45).rows
$rows.row | Group-Object label,model | Select-Object Name,Count
$count = @{real=0; fake=0}
$attempts = 0
foreach ($entry in $rows) {
    $row = $entry.row
    $label = [string]$row.label
    if ($label -notin 'real','fake' -or $count[$label] -ge $limit) { continue }
    if ($label -eq 'fake' -and !$row.model) { continue }
    $url = [uri]$row.image.src
    if ($url.Scheme -ne 'https' -or $url.Host -ne 'datasets-server.huggingface.co') { continue }
    if ($row.image.width * $row.image.height -gt 20000000) { continue }
    $path = Join-Path $folder ([string][int]$entry.row_idx + '.json')
    if (Test-Path -LiteralPath $path) { $count[$label] += 1; continue }
    if (++$attempts -gt (2 * $limit + 4)) { break }
    $bytes = & curl.exe -fs --max-filesize 2097152 --max-time 25 --output "$path.part" $url.AbsoluteUri
    if ($LASTEXITCODE -ne 0) { continue }
    $hash = (Get-FileHash -LiteralPath "$path.part" -Algorithm SHA256).Hash.ToLower()
    $record = [ordered]@{id=$row.row_id; label=$label; model=$row.model; source_sha=$row.image_sha256; sha=$hash}
    $target = Join-Path $folder "$hash.img"
    if (!(Test-Path -LiteralPath $target)) { Move-Item -LiteralPath "$path.part" -Destination $target }
    $record | ConvertTo-Json | Set-Content -LiteralPath $path -Encoding UTF8
    $count[$label] += 1
}
Write-Output "real=$($count.real) fake=$($count.fake)"
