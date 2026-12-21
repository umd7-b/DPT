param([switch]$FieldsOnly)
$ErrorActionPreference = 'Stop'
$reportRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$reportTarget = Join-Path $reportRoot 'reports\BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.docx'
$reportPdf = Join-Path $reportRoot 'reports\BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.pdf'
$reportLog = Join-Path $PSScriptRoot 'word_render.log'
function Write-ReportLog([string]$message) {
    ((Get-Date -Format o) + ' ' + $message) | Out-File -LiteralPath $reportLog -Encoding UTF8 -Append
    Write-Output $message
}
$reportWord = $null
$reportDoc = $null
try {
    $reportWord = New-Object -ComObject Word.Application
    $reportWord.Visible = $false
    $reportWord.DisplayAlerts = 0
    $reportWord.Options.SaveNormalPrompt = $false
    $reportWord.Options.PrintBackground = $false
    Write-ReportLog ('Word ' + $reportWord.Version)
    $reportDoc = $reportWord.Documents.Open($reportTarget,$false,$false)
    Write-ReportLog 'Opened completed DOCX'
    $reportDoc.Repaginate()
    $reportDoc.Fields.Update() | Out-Null
    foreach ($reportToc in $reportDoc.TablesOfContents) { $reportToc.Update() }
    $reportDoc.Repaginate()
    foreach ($reportToc in $reportDoc.TablesOfContents) { $reportToc.UpdatePageNumbers() }
    $reportDoc.Fields.Update() | Out-Null
    Write-ReportLog ('Updated TOC; pages=' + $reportDoc.ComputeStatistics(2))
    $reportDoc.Save()
    Write-ReportLog 'Saved DOCX with field results'
    if (-not $FieldsOnly) {
        $reportDoc.SaveAs2($reportPdf,17)
        Write-ReportLog 'Saved PDF'
    }
    $reportDoc.Close(0)
    $reportDoc = $null
} finally {
    if ($null -ne $reportDoc) { $reportDoc.Close(0) }
    if ($null -ne $reportWord) { $reportWord.Quit() }
}
