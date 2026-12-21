$ErrorActionPreference = 'Stop'
$chapterRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$chapterPath = Join-Path $chapterRoot 'reports\DATABASE_REPORT.docx'
$chapterPdf = Join-Path $chapterRoot 'reports\DATABASE_REPORT.pdf'
$chapterWord = $null
$chapterDocument = $null
try {
    $chapterWord = New-Object -ComObject Word.Application
    $chapterWord.Visible = $false
    $chapterWord.DisplayAlerts = 0
    $chapterWord.Options.SaveNormalPrompt = $false
    $chapterWord.Options.PrintBackground = $false
    $chapterDocument = $chapterWord.Documents.Open($chapterPath, $false, $false)
    $chapterDocument.Fields.Update() | Out-Null
    $chapterDocument.Repaginate()
    $chapterPages = $chapterDocument.ComputeStatistics(2)
    $chapterDocument.Save()
    $chapterDocument.ExportAsFixedFormat($chapterPdf, 17)
    [pscustomobject]@{ WordVersion=$chapterWord.Version; Pages=$chapterPages; Pdf=$chapterPdf } | ConvertTo-Json
    $chapterDocument.Close(0)
    $chapterDocument = $null
} finally {
    if ($null -ne $chapterDocument) { $chapterDocument.Close(0) }
    if ($null -ne $chapterWord) { $chapterWord.Quit() }
}
