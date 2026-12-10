$ErrorActionPreference = 'Stop'
$root = Join-Path $env:RUNNER_TEMP 'carcode-8540'
$setup = Join-Path $root 'setup'
$appdata = Join-Path $root 'Local'
$roaming = Join-Path $root 'Roaming'
$app = Join-Path $appdata 'CarCode'
$python = Join-Path $appdata 'CarCode_Runtime\Python313'
$out = Join-Path $env:GITHUB_WORKSPACE 'release-output'
New-Item -ItemType Directory -Path $setup,$appdata,$roaming,$out | Out-Null
$b64 = Join-Path $PSScriptRoot 'pacchetto.b64'
$archive = Join-Path $root 'input.zip'
[IO.File]::WriteAllBytes($archive,[Convert]::FromBase64String((Get-Content $b64 -Raw)))
Expand-Archive -LiteralPath $archive -DestinationPath $setup
$u = Join-Path $setup 'CarCode-update.zip'
$m = Get-Content (Join-Path $setup 'version.json') -Raw | ConvertFrom-Json
if ($m.version -ne '8.5.40' -or $m.base_version -ne '8.5.7' -or (Get-FileHash $u -Algorithm SHA256).Hash -ne $m.sha256) { throw 'Manifest o archivio non corrispondente.' }
Copy-Item $u (Join-Path $setup 'patch.zip')
Copy-Item (Join-Path $setup 'version.json') (Join-Path $setup 'manifest.json')
$core = Join-Path $root 'core'
Expand-Archive -LiteralPath $u -DestinationPath $core
Copy-Item (Join-Path $core 'carcode_update.py') $setup
$runtime = Join-Path $setup 'runtime'
$wheels = Join-Path $runtime 'wheels'
New-Item -ItemType Directory -Path $wheels | Out-Null
$exe = Join-Path $runtime 'python-3.13.17-amd64.exe'
Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.exe' -OutFile $exe
if ((Get-FileHash $exe -Algorithm SHA256).Hash -ne '5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190') { throw 'Hash del runtime Python inatteso.' }
$signature = Get-AuthenticodeSignature -LiteralPath $exe
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Python Software Foundation') { throw 'Firma Authenticode del runtime non valida.' }
python -m pip download --only-binary=:all: --require-hashes --no-deps -r (Join-Path $PSScriptRoot 'requirements-lock.txt') -d $wheels
if ($LASTEXITCODE -ne 0) { throw 'Dipendenze non corrispondenti.' }
$env:LOCALAPPDATA = $appdata
$env:APPDATA = $roaming
$p = Start-Process -FilePath $exe -ArgumentList @('/quiet','InstallAllUsers=0',('TargetDir="'+$python+'"'),'PrependPath=0','Include_launcher=0','Include_pip=1','Include_tcltk=1','Include_test=0','Include_doc=0','Shortcuts=0','AssociateFiles=0') -Wait -PassThru
if ($p.ExitCode -notin @(0,3010) -or !(Test-Path (Join-Path $python 'python.exe'))) { throw "Installazione runtime fallita: $($p.ExitCode)" }
Push-Location $setup
try {
    cmd.exe /d /c 'echo S|Installa_Tutto.bat'
    if ($LASTEXITCODE -ne 0) {
        Get-ChildItem (Join-Path $appdata 'CarCode_Setup_Logs') -Filter 'Setup_*.log' -ErrorAction SilentlyContinue | ForEach-Object { Get-Content $_.FullName -Tail 40 }
        throw "Installa_Tutto.bat non riuscito: $LASTEXITCODE"
    }
} finally { Pop-Location }
$v = Get-Content (Join-Path $app 'carcode_version.json') -Raw | ConvertFrom-Json
if ($v.version -ne '8.5.40') { throw 'Versione installata errata.' }
foreach ($f in $m.files.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath (Join-Path $app $f.Name)).Hash -ne $f.Value) { throw ("File diverso dal manifesto: "+$f.Name) }
}
if (!(Test-Path (Join-Path $app 'Avvia CarCode.bat')) -or (Test-Path (Join-Path $app 'licenza_otp.dat'))) { throw 'Stato prima installazione non valido.' }
$env:CARCODE_COLLAUDO_ISOLATO = '1'
Push-Location $app
try {
    & (Join-Path $app '.venv\Scripts\python.exe') -c "import runpy; m=runpy.run_path('CarCode.pyw',run_name='carcode_smoke'); a=m['App'](); a.update_idletasks(); assert a.title()=='CarCode'; assert hasattr(a,'_stato_google_badge'); assert a._nav_buttons['Dashboard'].cget('text')=='Dashboard'; a.destroy()"
    if ($LASTEXITCODE -ne 0) { throw 'Avvio grafico non riuscito.' }
} finally { Pop-Location }
Copy-Item $u,$(Join-Path $setup 'version.json') $out
Compress-Archive -Path (Join-Path $setup '*') -DestinationPath (Join-Path $out 'CarCode_8.5.40.zip')
