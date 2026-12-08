param([switch]$RegenerateLogical,[switch]$ExportOnly,[switch]$RelinkLogical,[switch]$ModelsOnly)
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$modelRoot = Join-Path $repoRoot 'models/member-b'
$diagramRoot = Join-Path $repoRoot 'docs/member-b/diagrams'
$evidenceRoot = Join-Path $repoRoot 'docs/member-b/evidence'
New-Item -ItemType Directory -Force -Path $diagramRoot,$evidenceRoot | Out-Null
$pd = New-Object -ComObject PowerDesigner.Application.16.7
$pd.InteractiveMode = 0 # im_Batch; the installed automation interface uses 0.
$schema = Get-Content -Raw -LiteralPath (Join-Path $repoRoot '.local/member-b/schema.json') | ConvertFrom-Json

# Close only this task's documents before reading edits made on disk.
foreach ($openModel in @($pd.Models)) {
    if ($openModel.Filename -and $openModel.Filename.StartsWith($modelRoot,[StringComparison]::OrdinalIgnoreCase)) {
        $openModel.Close($false)
    }
}
$native = [ordered]@{powerdesigner_version=$pd.Version;models=@()}
$paths = @('OnlineShopping.pdm','OnlineShopping.ldm','normalization/OnlineShopping_3NF.pdm')
if(Test-Path -LiteralPath (Join-Path $modelRoot 'normalization/OnlineShopping_3NF.ldm')){$paths+='normalization/OnlineShopping_3NF.ldm'}
foreach ($relative in $paths) {
    $path = Join-Path $modelRoot $relative
    $m = $pd.OpenModel($path,0)
    if (-not $m) { throw "PowerDesigner could not open $relative" }
    if ($relative -eq 'OnlineShopping.pdm' -and $RegenerateLogical) {
        $selection=$m.CreateSelection()
        foreach($t in $m.Tables){$selection.Objects.Add($t)}
        foreach($r in $m.References){$selection.Objects.Add($r)}
        foreach($d in $m.PhysicalDiagrams){$selection.Objects.Add($d)}
        $logical=$m.GenerateModel($selection,1598421368,'',$false)
        $logical.Name='Online Shopping - Logical Data Model';$logical.Code='online_shopping_ldm'
        $logical.Save((Join-Path $modelRoot 'OnlineShopping.ldm'),$false,'')
        $logical.Close($false)
    }
    $logicalModel = $relative.EndsWith('.ldm')
    if($logicalModel -and -not $ExportOnly){
        foreach($r in $m.Relationships){
            $definition=$schema.references | Where-Object {$_.name -eq $r.Code}
            $relationCode=$r.Code
            if(-not $definition){$r.Name='N:N via Order Item';$r.Code=$relationCode;continue}
            $childTable=$schema.tables.($definition.child)
            $one=@($childTable.keys | Where-Object { @($_.columns | Where-Object { $_ -notin $definition.child_columns }).Count -eq 0 }).Count -gt 0
            $nullable=@($childTable.columns | Where-Object { $_.name -in $definition.child_columns -and -not $_.mandatory }).Count -gt 0
            $children=if($one){'0,1'}else{'0,n'}
            $owner=if($nullable){'0,1'}else{'1,1'}
            # Reopening LDM files can reorder relationship ends. Assign roles to
            # the actual current endpoints, then verify the parent after reload.
            if($r.Object1.Code -eq $definition.parent){
                $r.Entity1ToEntity2RoleCardinality=$children
                $r.Entity2ToEntity1RoleCardinality=$owner
                if($one){$r.DominantRole='A'}
            }else{
                $r.Entity1ToEntity2RoleCardinality=$owner
                $r.Entity2ToEntity1RoleCardinality=$children
                if($one){$r.DominantRole='B'}
            }
            if($definition.child -in @('favorite','cart')){
                $r.DependentRole=if($r.Object1.Code -eq $definition.child){'A'}else{'B'}
            }
            $friendly=@{fk_address_user='owns';fk_order_buyer='places';fk_payment_order='has payment';fk_order_item_order='has lines';fk_order_item_product='appears on'}[$relationCode]
            if($friendly){$r.Name=$friendly;$r.Code=$relationCode}
        }
    }
    $diagrams = if($logicalModel){$m.LogicalDiagrams}else{$m.PhysicalDiagrams}
    $prefix = if($logicalModel -and $relative.Contains('3NF')){'3nf-ldm'}elseif($logicalModel){'ldm'}elseif($relative.Contains('3NF')){'3nf-pdm'}else{'pdm'}
    foreach($d in $diagrams){
        if($logicalModel -and $RelinkLogical){
            $entityByCode=@{};foreach($e in $m.Entities){$entityByCode[$e.Code]=$e}
            foreach($r in $m.Relationships){
                if($r.Code -eq 'order_product_summary' -and -not $d.Code.StartsWith('04')){continue}
                $symbol1=$d.FindSymbol($entityByCode[$r.Object1.Code],$false)
                $symbol2=$d.FindSymbol($entityByCode[$r.Object2.Code],$false)
                if($symbol1 -and $symbol2){$null=$d.AttachLinkObject($r,$symbol1,$symbol2)}
            }
            if(-not $d.Code.StartsWith('04')){$null=$d.AutoLayout()}
        }
        if($logicalModel -and $d.Code.StartsWith('04')){
            $d.DisplayPreferences=$d.DisplayPreferences.Replace('Entity.Attributes=Yes','Entity.Attributes=No')
        }
        if(-not $ExportOnly){
            foreach($s in $d.Symbols){ $null=$d.AdjustSymbolToText($s,$false,$false) }
            $null=$d.AutoLayout()
        }
        $number=$d.Code.Substring(0,2)
        if(-not $ModelsOnly){
            $d.ExportImage((Join-Path $diagramRoot "$prefix-$number.png"))
            $d.ExportImage((Join-Path $diagramRoot "$prefix-$number.emf"))
        }
    }
    $m.Save($path,$false,'')
    if($logicalModel){
        $m.Close($false);$m=$pd.OpenModel($path,0)
        $logicalSchema=if($relative.Contains('3NF')){Get-Content -Raw -LiteralPath (Join-Path $repoRoot '.local/member-b/schema-3nf.json') | ConvertFrom-Json}else{$schema}
        foreach($r in $m.Relationships){
            $definition=$logicalSchema.references | Where-Object {$_.name -eq $r.Code}
            if($definition -and ($r.ParentEntity.Code -ne $definition.parent -or $r.ChildEntity.Code -ne $definition.child)){
                throw "Reopened LDM parent/child mismatch for $($r.Code): $($r.ParentEntity.Code) -> $($r.ChildEntity.Code)"
            }
        }
        $diagrams=$m.LogicalDiagrams
    }
    $record=[ordered]@{file=$relative;native_open=$true;diagrams=$diagrams.Count;diagrams_exported=(-not $ModelsOnly)}
    if($logicalModel){
        $record.entities=$m.Entities.Count;$record.relationships=$m.Relationships.Count
        $record.cardinalities=@($m.Relationships | ForEach-Object {
            [ordered]@{code=$_.Code;object1=$_.Object1.Code;object2=$_.Object2.Code;parent=$_.ParentEntity.Code;child=$_.ChildEntity.Code;forward=$_.Entity1ToEntity2RoleCardinality;backward=$_.Entity2ToEntity1RoleCardinality;generated=$_.Generated}
        })
    }else{
        $record.tables=$m.Tables.Count;$record.references=$m.References.Count;$record.views=$m.Views.Count
        $record.triggers=($m.Tables | ForEach-Object {$_.Triggers.Count} | Measure-Object -Sum).Sum
    }
    $m.Close($false)
    $hashBytes=[Text.Encoding]::UTF8.GetBytes([IO.File]::ReadAllText($path).Replace("`r`n","`n"))
    $sha=[Security.Cryptography.SHA256]::Create()
    try {$record.sha256_lf=[BitConverter]::ToString($sha.ComputeHash($hashBytes)).Replace('-','').ToLowerInvariant()} finally {$sha.Dispose()}
    $native.models+=,$record
    Write-Host "$relative saved and checked ($($record.diagrams) diagrams; exported=$(-not $ModelsOnly))."
}
$native | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $evidenceRoot 'native-model-check.json') -Encoding utf8
Write-Host 'Native PowerDesigner validation complete.'
