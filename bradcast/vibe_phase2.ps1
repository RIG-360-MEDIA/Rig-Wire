$ErrorActionPreference = 'Continue'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONUTF8 = '1'
$log = 'C:\Users\sshuser\tts_ab\vibe.log'
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); ("$t  $m") | Tee-Object -FilePath $log -Append }
$conda = 'C:\Users\sshuser\miniconda3\Scripts\conda.exe'
$out = 'C:\Users\sshuser\tts_ab\vibe_out'
Get-ChildItem "$out\*.wav" -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue

L "stopping TabbyAPI to free GPU"
schtasks /Change /TN "TabbyWatchdog" /DISABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyWatchdog" 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 8
L ("GPU free: " + (nvidia-smi --query-gpu=memory.free --format=csv,noheader))

L "GENERATION (VibeVoice-1.5B, full precision bf16, voice=Frank)"
Set-Location C:\Users\sshuser\VibeVoice
& $conda run --no-capture-output -n vibe python demo/inference_from_file.py --model_path vibevoice/VibeVoice-1.5B --txt_path C:\Users\sshuser\script_vibe.txt --speaker_names Frank --output_dir $out --device cuda 2>&1 | ForEach-Object { L $_ }
L "generation exit=$LASTEXITCODE"

L "restoring TabbyAPI (always)"
schtasks /Change /TN "TabbyWatchdog" /ENABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 2
schtasks /Run /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 38
try { L ("TabbyAPI :5000 HTTP " + (Invoke-WebRequest -Uri "http://127.0.0.1:5000/v1/models" -TimeoutSec 8 -UseBasicParsing).StatusCode) } catch { L "TabbyAPI warming/down" }

$w = Get-ChildItem "$out\*.wav" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
if ($w) { L ("RESULT " + $w.FullName + " " + [math]::Round($w.Length/1MB,2) + " MB") } else { L "RESULT: no wav" }
L "ALLDONE"
