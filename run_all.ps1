$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not $env:PURPLEAIR_DATA) {
    Write-Error "Set `$env:PURPLEAIR_DATA to the directory containing sonoma/ and camp_fire/."
    exit 1
}

python analysis/field_sign_sonoma.py
python analysis/field_sign_2018.py
python analysis/sonoma_list_concentrations.py
python analysis/campfire_list_concentrations.py
python analysis/trigger_proxy.py
python analysis/sonoma_robust.py
python analysis/campfire_robust.py
python analysis/file_ambiguity.py
python analysis/k_scheme.py
