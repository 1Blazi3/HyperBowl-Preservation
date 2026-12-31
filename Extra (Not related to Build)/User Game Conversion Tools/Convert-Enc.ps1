param(
    [Parameter(Mandatory = $true)]
    [string]$SourceFile,

    [Parameter(Mandatory = $true)]
    [string]$DestinationFile
)

if (-not (Test-Path -LiteralPath $SourceFile -PathType Leaf)) {
    Write-Host "ERROR: Source file not found: $SourceFile" -ForegroundColor Red
    exit 1
}

try {
    [byte[]]$Data = [System.IO.File]::ReadAllBytes($SourceFile)

    for ($i = 0; $i -lt $Data.Length; $i++) {
        $Data[$i] = $Data[$i] -bxor 0xFF
    }

    [System.IO.File]::WriteAllBytes($DestinationFile, $Data)

    Write-Host "Successfully converted file." -ForegroundColor Green
    Write-Host "Source:      $SourceFile"
    Write-Host "Destination: $DestinationFile"
    Write-Host "Size:        $($Data.Length) bytes"
}
catch {
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}