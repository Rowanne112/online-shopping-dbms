param([string]$Python='python')
$ErrorActionPreference='Stop'
$repoRoot=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$initialLocation=Get-Location
function Invoke-BPython([string[]]$Arguments){
    & $Python @Arguments
    if($LASTEXITCODE -ne 0){throw ('B authoring step failed: '+($Arguments -join ' '))}
}
try {
    Set-Location -LiteralPath $repoRoot
    Invoke-BPython -Arguments @('tools/member_b/build_models.py','models/member-b/OnlineShopping.pdm')
    & (Join-Path $PSScriptRoot 'finalize_models.ps1') -RegenerateLogical
    Invoke-BPython -Arguments @('tools/member_b/prepare_logical.py')
    & (Join-Path $PSScriptRoot 'finalize_models.ps1')
    Invoke-BPython -Arguments @('tools/member_b/verify_models.py','repair')
    Invoke-BPython -Arguments @('tools/member_b/verify_models.py','relink')
    & (Join-Path $PSScriptRoot 'finalize_models.ps1') -ExportOnly -RelinkLogical
    Invoke-BPython -Arguments @('tools/member_b/verify_models.py','beautify')
    Invoke-BPython -Arguments @('tools/member_b/verify_models.py','selected_ldm')
    Invoke-BPython -Arguments @('tools/member_b/optimize_selected.py')
    Invoke-BPython -Arguments @('tools/member_b/verify_models.py','pad')
    & (Join-Path $PSScriptRoot 'finalize_models.ps1') -ExportOnly
    Invoke-BPython -Arguments @('tools/member_b/verify_models.py','trim')
    Invoke-BPython -Arguments @('tools/member_b/schema_sql.py')
    Invoke-BPython -Arguments @('tools/member_b/verify_models.py','audit','--write-evidence')
    Invoke-BPython -Arguments @('tools/member_b/export_diagram_pdfs.py')
    Invoke-BPython -Arguments @('tools/member_b/build_handoff.py')
    Write-Host 'B model/report authoring completed. Render and inspect the final DOCX before delivery.'
} finally {
    Set-Location -LiteralPath $initialLocation.Path
}
