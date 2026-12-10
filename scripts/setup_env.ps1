# Crée l'environnement virtuel Python 3.11 de PulmoAI (Windows PowerShell).
# Utilisation, depuis la racine du projet : .\scripts\setup_env.ps1
$ErrorActionPreference = "Stop"

# Choix de l'interpréteur : lanceur py (3.11 puis 3.12) en priorité, sinon python
$exe = "python"
$exeArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) {
    foreach ($v in "3.11", "3.12") {
        & py "-$v" --version *> $null
        if ($LASTEXITCODE -eq 0) { $exe = "py"; $exeArgs = @("-$v"); break }
    }
}

$version = & $exe @exeArgs -c "import sys; print('%d.%d' % sys.version_info[:2])"
if ([version]$version -lt [version]"3.11") {
    throw "Python 3.11 ou supérieur est requis (trouvé : $version). Installez-le depuis python.org."
}
Write-Host "Python $version utilisé pour créer venv"

& $exe @exeArgs -m venv venv
& .\venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
& .\venv\Scripts\python.exe -m pip install -r requirements.txt
& .\venv\Scripts\python.exe -c "import pandas, requests, yaml; print('OK')"
Write-Host "Environnement prêt. Activez-le avec : .\venv\Scripts\Activate.ps1"
