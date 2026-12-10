$ErrorActionPreference='Stop'
$env:PYTHONUTF8='1'
$root=Join-Path $env:RUNNER_TEMP 'carcode-setup-exe'
$out=Join-Path $env:GITHUB_WORKSPACE 'download-output'
$local=Join-Path $root 'Local'
$roaming=Join-Path $root 'Roaming'
New-Item -ItemType Directory -Path $root,$out,$local,$roaming | Out-Null
$payload=Join-Path $root 'payload.zip'
Copy-Item (Join-Path $PSScriptRoot 'release/CarCode_8.5.48.zip') $payload
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$exe=Join-Path $out 'CarCodeSetup.exe'
$payloadIcon=Join-Path $root 'CarCode.ico'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$outer=[IO.Compression.ZipFile]::OpenRead($payload)
try {
  $patch=Join-Path $root 'core.zip'
  [IO.Compression.ZipFileExtensions]::ExtractToFile($outer.GetEntry('CarCode-update.zip'),$patch)
} finally { $outer.Dispose() }
$core=[IO.Compression.ZipFile]::OpenRead($patch)
try { [IO.Compression.ZipFileExtensions]::ExtractToFile($core.GetEntry('CarCode.ico'),$payloadIcon) } finally { $core.Dispose() }
$fullHash=(Get-FileHash -LiteralPath $payload -Algorithm SHA256).Hash.ToLowerInvariant()
$template=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'CarCodeSetup.cs') -Raw
$oldHash='c310f29ed3cc1fa653bf07a383a2b3559b16097ff878b4811461f404793cd4a7'
if(!($template.Contains('PayloadHash = "'+$oldHash+'"'))) { throw 'Checksum sorgente inatteso.' }
$compiledSource=Join-Path $root 'CarCodeSetup.cs'
$template.Replace($oldHash,$fullHash) | Set-Content -LiteralPath $compiledSource -Encoding utf8
& $csc /nologo /target:winexe /platform:x64 /optimize+ /utf8output /codepage:65001 "/out:$exe" "/resource:$payload,CarCodePayload" "/win32icon:$payloadIcon" /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll $compiledSource
if ($LASTEXITCODE -ne 0 -or !(Test-Path $exe)) { throw 'Compilazione EXE non riuscita.' }
$env:LOCALAPPDATA=$local
$env:APPDATA=$roaming
$p=Start-Process -FilePath $exe -PassThru
try {
  $deadline=(Get-Date).AddSeconds(30)
  do { $p.Refresh(); if($p.HasExited) { throw 'Finestra installer non avviata.' }; if($p.MainWindowHandle -ne 0) { break }; Start-Sleep -Seconds 1 } while((Get-Date) -lt $deadline)
  if($p.MainWindowHandle -eq 0 -or $p.MainWindowTitle -notlike '*Installa CarCode*') { throw 'Finestra di installazione non visibile.' }
  Write-Host 'PASS: il file EXE pubblico apre la finestra Installa CarCode.'
} finally { if(!$p.HasExited) { $null=$p.CloseMainWindow(); if(!$p.WaitForExit(5000)) { Stop-Process -Id $p.Id -Force } } }
$verify=Join-Path $root 'check-engine.ps1'
@'
param([string]$exe)
$ErrorActionPreference='Stop'
$assembly=[Reflection.Assembly]::LoadFile($exe)
$type=$assembly.GetType('CarCodeSetup',$true)
$flags=[Reflection.BindingFlags]'Static,NonPublic'
$method=$type.GetMethod('Install',$flags)
$log=$type.GetMethod('NewLog',$flags).Invoke($null,@())
try { $method.Invoke($null,@($log)) | Out-Null } catch { if(Test-Path $log) { Get-Content $log -Tail 80 }; throw }
$app=Join-Path $env:LOCALAPPDATA 'CarCode'
$m=Get-Content (Join-Path $app 'carcode_version.json') -Raw | ConvertFrom-Json
if($m.version -ne '8.5.48' -or !(Test-Path (Join-Path $app '.venv\Scripts\pythonw.exe')) -or (Test-Path (Join-Path $app 'licenza_otp.dat'))) { throw 'Stato prima installazione non valido.' }
$sentinel=Join-Path $app 'carcode-locale-test.txt'
Set-Content -LiteralPath $sentinel 'Dati aziendali simulati: non modificare'
$before=(Get-FileHash (Join-Path $app 'CarCode.pyw')).Hash
$declined=$false
try { $method.Invoke($null,@($log)) | Out-Null } catch { if($_.Exception.InnerException.Message -like 'CarCode * installato*') { $declined=$true } else { throw } }
if(!$declined -or (Get-FileHash (Join-Path $app 'CarCode.pyw')).Hash -ne $before -or (Get-Content -LiteralPath $sentinel) -ne 'Dati aziendali simulati: non modificare') { throw 'Installazione esistente non protetta.' }
Write-Host 'PASS: motore installatore .exe e protezione PC esistente.'
'@ | Set-Content -LiteralPath $verify -Encoding utf8
& (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoProfile -NonInteractive -File $verify -exe $exe
if($LASTEXITCODE -ne 0) { throw 'Verifica motore installer non riuscita.' }
$app=Join-Path $env:LOCALAPPDATA 'CarCode'
$env:CARCODE_COLLAUDO_ISOLATO='1'
$env:CARCODE_MODALITA_SICURA='1'
& (Join-Path $app '.venv\Scripts\python.exe') (Join-Path $PSScriptRoot 'test_ui.py')
if($LASTEXITCODE -ne 0){ throw 'Impossibile verificare il layout su Windows.' }
& (Join-Path $app '.venv\Scripts\python.exe') (Join-Path $PSScriptRoot 'check_native_app_windows.py') $app
if($LASTEXITCODE -ne 0){ throw 'Impossibile verificare i selettori nativi di Windows.' }
& (Join-Path $app '.venv\Scripts\python.exe') (Join-Path $PSScriptRoot 'test_layout_sku.py') $app
if($LASTEXITCODE -ne 0){ throw 'Impossibile verificare il flusso Varianti e SKU.' }
& (Join-Path $app '.venv\Scripts\python.exe') (Join-Path $PSScriptRoot 'test_aggiorna.py') $app
if($LASTEXITCODE -ne 0){ throw 'Impossibile verificare il menu Dispositivi e Pack.' }
& (Join-Path $app '.venv\Scripts\python.exe') (Join-Path $PSScriptRoot 'test_dispositivi.py') $app
if($LASTEXITCODE -ne 0){ throw 'Impossibile verificare la lista e la revoca dei palmari.' }
& (Join-Path $app '.venv\Scripts\python.exe') (Join-Path $PSScriptRoot 'test_stop.py') $app
if($LASTEXITCODE -ne 0){ throw 'Impossibile verificare l’arresto dell’invio ai palmari.' }
$hash=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
Set-Content -LiteralPath (Join-Path $out "CarCodeSetup.exe.sha256") -Encoding ascii -Value "$hash  CarCodeSetup.exe"
