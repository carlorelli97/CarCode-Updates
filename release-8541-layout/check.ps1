$ErrorActionPreference='Stop'
$root=Join-Path $env:RUNNER_TEMP 'carcode-setup-exe'
$out=Join-Path $env:GITHUB_WORKSPACE 'download-output'
$local=Join-Path $root 'Local'
$roaming=Join-Path $root 'Roaming'
New-Item -ItemType Directory -Path $root,$out,$local,$roaming | Out-Null
$payload=Join-Path $root 'payload.zip'
Copy-Item (Join-Path $PSScriptRoot 'release/CarCode_8.5.41.zip') $payload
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
& $csc /nologo /target:winexe /platform:x64 /optimize+ /utf8output /codepage:65001 "/out:$exe" "/resource:$payload,CarCodePayload" "/win32icon:$payloadIcon" /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll (Join-Path $PSScriptRoot 'CarCodeSetup.cs')
if ($LASTEXITCODE -ne 0 -or !(Test-Path $exe)) { throw 'Compilazione EXE non riuscita.' }
$env:LOCALAPPDATA=$local
$env:APPDATA=$roaming
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
function Await-Button($p,$name,$seconds) {
  $deadline=(Get-Date).AddSeconds($seconds)
  do {
    $p.Refresh()
    if($p.HasExited) { throw 'Installer chiuso prima del completamento.' }
    if($p.MainWindowHandle -ne 0) {
      $ui=[System.Windows.Automation.AutomationElement]::FromHandle($p.MainWindowHandle)
      $condition=[System.Windows.Automation.PropertyCondition]::new([System.Windows.Automation.AutomationElement]::NameProperty,$name)
      $buttonType=[System.Windows.Automation.PropertyCondition]::new(
        [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
        [System.Windows.Automation.ControlType]::Button)
      $both=[System.Windows.Automation.AndCondition]::new($condition,$buttonType)
      $all=$ui.FindAll([System.Windows.Automation.TreeScope]::Descendants,$both)
      foreach($b in $all) {
        $pattern=$null
        if($b.Current.IsEnabled -and !$b.Current.IsOffscreen -and
           $b.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern,[ref]$pattern)) { return $b }
      }
    }
    Start-Sleep -Seconds 1
  } while((Get-Date) -lt $deadline)
  Get-ChildItem (Join-Path $local 'CarCode_Setup_Logs') -File -ErrorAction SilentlyContinue | Select-Object -Last 3 | ForEach-Object { Get-Content $_.FullName -Tail 30 | Write-Host }
  throw "Pulsante non disponibile: $name"
}
function Click-Button($button) {
  ($button.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)).Invoke()
}
$app=Join-Path $local 'CarCode'
$p=Start-Process -FilePath $exe -PassThru
try {
  Click-Button (Await-Button $p 'Installa' 30)
  $null=Await-Button $p 'Apri CarCode' 600
  $installed=Get-Content (Join-Path $app 'carcode_version.json') -Raw | ConvertFrom-Json
  if ($installed.version -ne '8.5.41' -or !(Test-Path (Join-Path $app '.venv\Scripts\pythonw.exe'))) { throw 'Installazione incompleta.' }
  if (Test-Path (Join-Path $app 'licenza_otp.dat')) { throw 'Il pacchetto contiene una licenza.' }
  Click-Button (Await-Button $p 'Chiudi' 10)
  if(!$p.WaitForExit(15000)) { throw 'Impossibile chiudere il setup.' }
} finally { if(!$p.HasExited) { Stop-Process -Id $p.Id -Force } }
$env:CARCODE_COLLAUDO_ISOLATO='1'
$env:CARCODE_MODALITA_SICURA='1'
& (Join-Path $app '.venv\Scripts\python.exe') (Join-Path $PSScriptRoot 'test_ui.py')
if($LASTEXITCODE -ne 0){ throw 'Impossibile verificare il layout su Windows.' }
$sentinel=Join-Path $app 'carcode-locale-test.txt'
Set-Content -LiteralPath $sentinel 'Dati aziendali simulati: non modificare'
$before=(Get-FileHash (Join-Path $app 'CarCode.pyw')).Hash
$p=Start-Process -FilePath $exe -PassThru
try {
  $null=Await-Button $p 'Apri CarCode' 30
  if((Get-FileHash (Join-Path $app 'CarCode.pyw')).Hash -ne $before -or
      (Get-Content -LiteralPath $sentinel) -ne 'Dati aziendali simulati: non modificare') { throw 'Installazione esistente modificata.' }
  Click-Button (Await-Button $p 'Chiudi' 10)
  if(!$p.WaitForExit(15000)) { throw 'Impossibile chiudere il setup.' }
} finally { if(!$p.HasExited) { Stop-Process -Id $p.Id -Force } }
$hash=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
Set-Content -LiteralPath (Join-Path $out 'CarCodeSetup.exe.sha256') -Encoding ascii -Value "$hash  CarCodeSetup.exe"
Write-Host 'PASS: installer grafico su Windows e protezione installazione esistente.'
