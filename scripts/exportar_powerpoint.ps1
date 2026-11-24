# Exportación opcional mediante Office instalado; no modifica el PPTX original.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$ppt = New-Object -ComObject PowerPoint.Application
$beforeCount = $ppt.Presentations.Count
$deck = $null
try {
    $deck = $ppt.Presentations.Open((Join-Path $projectRoot 'presentacion/presentacion_urgentia.pptx'), -1, 0, 0)
    $issues = @()
    foreach ($slide in $deck.Slides) {
        foreach ($shape in $slide.Shapes) {
            if ($shape.HasTextFrame -and $shape.TextFrame.HasText) {
                $bound = $shape.TextFrame2.TextRange.BoundHeight
                if ($bound -gt ($shape.Height + 3)) {
                    $issues += ('Slide {0}: {1}, texto {2} > cuadro {3}' -f $slide.SlideIndex, $shape.Name, $bound, $shape.Height)
                }
            }
        }
    }
    if ($issues.Count) { throw ($issues -join [Environment]::NewLine) }
    $deck.SaveAs((Join-Path $projectRoot 'presentacion/presentacion_urgentia.pdf'), 32)
    'PowerPoint abrio las 8 diapositivas y exporto el PDF. Sin desbordamientos de texto detectados.' |
        Set-Content -Encoding UTF8 (Join-Path $projectRoot 'analisis/revision_powerpoint.txt')
    Write-Output 'PPTX verificado y PDF exportado por PowerPoint.'
}
finally {
    if ($null -ne $deck) { $deck.Close() }
    if ($beforeCount -eq 0) { $ppt.Quit() }
}
