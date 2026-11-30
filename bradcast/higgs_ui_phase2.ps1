$ErrorActionPreference = 'Continue'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONUTF8 = '1'
$env:PYTORCH_CUDA_ALLOC_CONF = 'expandable_segments:True'
$log = 'C:\Users\sshuser\tts_ab\higgs.log'
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); ("$t  $m") | Tee-Object -FilePath $log -Append }
$conda = 'C:\Users\sshuser\miniconda3\Scripts\conda.exe'

L "PHASE2 stopping TabbyAPI to free GPU"
schtasks /Change /TN "TabbyWatchdog" /DISABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyWatchdog" 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 8
$free = (nvidia-smi --query-gpu=memory.free --format=csv,noheader)
L "GPU free now: $free"

L "PHASE2 generation start (fork engine, bf16)"
Set-Location C:\Users\sshuser\higgs-ui\app
& $conda run --no-capture-output -n higgs python C:\Users\sshuser\higgs-ui\app\higgs_ui_gen.py 2>&1 | ForEach-Object { L $_ }
L "PHASE2 generation exit=$LASTEXITCODE"

L "PHASE2 restoring TabbyAPI (always, even on failure)"
schtasks /Change /TN "TabbyWatchdog" /ENABLE 2>&1 | Out-Null
schtasks /Run /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 22
try { $code = (Invoke-WebRequest -Uri "http://127.0.0.1:5000/v1/models" -TimeoutSec 8 -UseBasicParsing).StatusCode; L "TabbyAPI :5000 HTTP $code" } catch { L "TabbyAPI still warming/down" }

if (Test-Path C:\Users\sshuser\tts_ab\out_higgs.wav) { $f = Get-Item C:\Users\sshuser\tts_ab\out_higgs.wav; L ("RESULT out_higgs.wav " + [math]::Round($f.Length/1MB,2) + " MB") }
else { L "RESULT: no wav" }
L "ALLDONE"
