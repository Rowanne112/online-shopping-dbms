$ErrorActionPreference='Stop'
$repoRoot=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$reportPath=Join-Path $repoRoot 'docs/member-b/database-design.docx'
$pdfPath=Join-Path $repoRoot 'docs/member-b/database-design.pdf'
$word=New-Object -ComObject Word.Application
$previousAlerts=$word.DisplayAlerts
$beforeDocuments=$word.Documents.Count
try {
    $word.DisplayAlerts=0
    $doc=$word.Documents.Open($reportPath,$false,$true)
    $doc.Repaginate()
    $null=$doc.Fields.Update()
    $doc.ExportAsFixedFormat($pdfPath,17)
    $record=[ordered]@{engine='Microsoft Word';version=$word.Version;pages=$doc.ComputeStatistics(2);source='docs/member-b/database-design.docx';output='docs/member-b/database-design.pdf'}
    $record | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $repoRoot '.local/member-b/word-render.json') -Encoding utf8
    $doc.Close(0)
    Write-Host ($record | ConvertTo-Json -Compress)
} finally {
    $word.DisplayAlerts=$previousAlerts
    if($beforeDocuments -eq 0 -and $word.Documents.Count -eq 0){$word.Quit()}
}
