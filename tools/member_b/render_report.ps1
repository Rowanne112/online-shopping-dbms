$ErrorActionPreference='Stop'
$repoRoot=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$reportPath=Join-Path $repoRoot 'docs/member-b/database-design.docx'
$pdfPath=Join-Path $repoRoot 'docs/member-b/database-design.pdf'
$word=New-Object -ComObject Word.Application
$previousAlerts=$word.DisplayAlerts
$beforeDocuments=$word.Documents.Count
$doc=$null
$pdfTemp=Join-Path (Split-Path $pdfPath -Parent) ('.report-render.'+[guid]::NewGuid().ToString('N')+'.pdf')
try {
    $word.DisplayAlerts=0
    $doc=$word.Documents.Open($reportPath,$false,$true)
    $doc.Repaginate()
    $null=$doc.Fields.Update()
    $doc.ExportAsFixedFormat($pdfTemp,17)
    $record=[ordered]@{engine='Microsoft Word';version=$word.Version;pages=$doc.ComputeStatistics(2);source='docs/member-b/database-design.docx';output='docs/member-b/database-design.pdf'}
    if(Test-Path -LiteralPath $pdfPath){[IO.File]::Replace($pdfTemp,$pdfPath,[System.Management.Automation.Language.NullString]::Value)}else{[IO.File]::Move($pdfTemp,$pdfPath)}
    $work=Join-Path $repoRoot '.local/member-b'
    New-Item -ItemType Directory -Force -Path $work | Out-Null
    $record | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $work 'word-render.json') -Encoding utf8
    Write-Host ($record | ConvertTo-Json -Compress)
} finally {
    if($doc){$doc.Close(0)}
    if(Test-Path -LiteralPath $pdfTemp){Remove-Item -LiteralPath $pdfTemp}
    $word.DisplayAlerts=$previousAlerts
    if($beforeDocuments -eq 0 -and $word.Documents.Count -eq 0){$word.Quit()}
}
