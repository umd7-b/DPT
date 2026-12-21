$ErrorActionPreference = 'Stop'
$chapterRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$chapterConverter = Join-Path $PSScriptRoot 'renderer\portable\LibreOffice\program\soffice.com'
if (-not (Test-Path -LiteralPath $chapterConverter)) {
    throw 'Portable converter missing. Recreate it using renderer/extract_portable.py and the authenticated official MSI recorded in the evidence.'
}
$chapterProfilePath = Join-Path $PSScriptRoot 'lo_profile'
$chapterProfileUri = ([System.Uri]$chapterProfilePath).AbsoluteUri
& $chapterConverter "-env:UserInstallation=$chapterProfileUri" --headless --convert-to pdf --outdir (Join-Path $chapterRoot 'reports') (Join-Path $chapterRoot 'reports\DATABASE_REPORT.docx')
if ($LASTEXITCODE -ne 0) { throw "DOCX to PDF conversion failed: $LASTEXITCODE" }
