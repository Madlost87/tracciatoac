param(
    [ValidateSet('Info', 'Test', 'Demo', 'Osm', 'Scene', 'Addon', 'Plan', 'Blender', 'RealRoad', 'BuildRealRoad')]
    [string]$Task = 'Info'
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONUTF8 = '1'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$localSettings = Join-Path $PSScriptRoot 'windows.local.json'
if (-not (Test-Path -LiteralPath $localSettings)) {
    throw 'Manca windows.local.json: copia windows.local.example.json in windows.local.json e scrivi i percorsi di Blender e di content\tracks.'
}
$settings = Get-Content -LiteralPath $localSettings -Raw | ConvertFrom-Json
$blender = $settings.blender
$env:BLENDER_USER_RESOURCES = $settings.blender_user_resources
$env:ACTX_BLENDER = $blender

function Invoke-Checked {
    param([string]$Exe, [string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Operazione non riuscita (codice $LASTEXITCODE): $Exe" }
}

switch ($Task) {
    'Info' {
        Write-Host 'AC Track Exporter - ambiente Windows'
        Write-Host 'Comandi: .\windows.ps1 Test | Demo | Osm | Scene | Addon | Plan | Blender | RealRoad | BuildRealRoad'
        Write-Host "Blender: $blender"
        Write-Host "Circuiti AC: $($settings.tracks_dir)"
        Invoke-Checked $python @('--version')
    }
    'Test' {
        Invoke-Checked $python @('-m', 'pytest')
        Invoke-Checked $python @('-m', 'ruff', 'check', '.')
        Invoke-Checked $python @('-m', 'mypy')
    }
    'Demo' {
        Invoke-Checked $python @('-m', 'ac_track_exporter.cli', 'demo', 'build', '--replace')
        Invoke-Checked $python @('-m', 'ac_track_exporter.cli', 'inspect', 'build/actx_demo_ring/actx_demo_ring.kn5')
    }
    'Osm' {
        New-Item -ItemType Directory -Force -Path 'build' | Out-Null
        Invoke-Checked $python @('-m', 'ac_track_exporter.cli', 'osm-centerline', 'tests/fixtures/synthetic_road.osm', '--way', '101,102,103', '--smooth', '6', '--out', 'build/synthetic_road.centerline.json')
        Invoke-Checked $python @('-m', 'ac_track_exporter.cli', 'road', 'build/synthetic_road.centerline.json', 'build', '--slug', 'actx_synthetic_road', '--name', 'ACTX Synthetic Road', '--replace')
    }
    'Scene' {
        New-Item -ItemType Directory -Force -Path 'build' | Out-Null
        Invoke-Checked $blender @('--background', '--factory-startup', '--python-exit-code', '2', '--python', 'scripts/build_scene_blend.py', '--', '--save', 'build/actx_demo_ring.blend')
        Invoke-Checked $blender @('--background', 'build/actx_demo_ring.blend', '--python-exit-code', '2', '--python', 'scripts/windows_scene_setup.py', '--', 'actx_demo_ring')
    }
    'Addon' {
        New-Item -ItemType Directory -Force -Path 'dist' | Out-Null
        Invoke-Checked $blender @('--command', 'extension', 'build', '--source-dir', 'src/ac_track_exporter', '--output-dir', 'dist')
    }
    'Plan' {
        Invoke-Checked $python @('-m', 'ac_track_exporter.cli', 'install', 'build/actx_demo_ring', '--tracks-dir', $settings.tracks_dir, '--backup-dir', 'ac_backups')
    }
    'Blender' {
        Start-Process -FilePath $blender -ArgumentList @('"build/actx_demo_ring.blend"') -WindowStyle Normal
    }
    'RealRoad' {
        Start-Process -FilePath $blender -ArgumentList @('"build/mizzole-castagne/actx_mizzole_castagne.blend"') -WindowStyle Normal
    }
    'BuildRealRoad' {
        Invoke-Checked $blender @('--background', '--factory-startup', '--python-exit-code', '2', '--python', 'scripts/build_real_road.py', '--', '--project', 'projects/mizzole-castagne.json')
    }
}
