$ErrorActionPreference = 'Continue'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONUTF8 = '1'
$env:PYTORCH_CUDA_ALLOC_CONF = 'expandable_segments:True'
$log = 'C:\Users\sshuser\tts_ab\higgs2.log'
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); ("$t  $m") | Tee-Object -FilePath $log -Append }
$conda = 'C:\Users\sshuser\miniconda3\Scripts\conda.exe'

L "downloading higgs-tts-2-3b-base (Tabby stays UP, no GPU needed)"
& $conda run --no-capture-output -n higgstts python C:\Users\sshuser\dl_higgs2.py 2>&1 | Select-Object -Last 3 | ForEach-Object { L $_ }

L "stopping TabbyAPI to free GPU"
schtasks /Change /TN "TabbyWatchdog" /DISABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyWatchdog" 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 8
L ("GPU free: " + (nvidia-smi --query-gpu=memory.free --format=csv,noheader))

L "GENERATION (native transformers HiggsAudioV2)"
& $conda run --no-capture-output -n higgstts python C:\Users\sshuser\higgs_tts2_gen.py 2>&1 | ForEach-Object { L $_ }
L "generation exit=$LASTEXITCODE"

L "restoring TabbyAPI (always)"
schtasks /Change /TN "TabbyWatchdog" /ENABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 2
schtasks /Run /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 38
try { L ("TabbyAPI :5000 HTTP " + (Invoke-WebRequest -Uri "http://127.0.0.1:5000/v1/models" -TimeoutSec 8 -UseBasicParsing).StatusCode) } catch { L "TabbyAPI warming/down" }

if (Test-Path C:\Users\sshuser\tts_ab\out_higgs.wav) { $f = Get-Item C:\Users\sshuser\tts_ab\out_higgs.wav; L ("RESULT out_higgs.wav " + [math]::Round($f.Length/1MB,2) + " MB") }
else { L "RESULT: no wav" }
L "ALLDONE"
