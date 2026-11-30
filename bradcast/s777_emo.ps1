$ErrorActionPreference = 'Continue'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONUTF8 = '1'
$log = 'C:\Users\sshuser\tts_ab\vibe.log'
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); ("$t  $m") | Tee-Object -FilePath $log -Append }
$conda = 'C:\Users\sshuser\miniconda3\Scripts\conda.exe'
$out = 'C:\Users\sshuser\tts_ab\vibe_out'
$src = Join-Path $out 'script_vibe_emo_generated.wav'

L "stopping TabbyAPI (s777 emotion regen)"
schtasks /Change /TN "TabbyWatchdog" /DISABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyWatchdog" 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 8

Set-Location C:\Users\sshuser\VibeVoice
if (Test-Path $src) { Remove-Item $src -Force -ErrorAction SilentlyContinue }
& $conda run --no-capture-output -n vibe python demo/inference_from_file.py --model_path vibevoice/VibeVoice-1.5B --txt_path C:\Users\sshuser\script_vibe_emo.txt --speaker_names Frank --cfg_scale 1.3 --output_dir $out --device cuda --seed 777 2>&1 | Select-String -Pattern "Audio duration|Saved output|Error|Traceback" | ForEach-Object { L $_.Line.Trim() }
if (Test-Path $src) { Move-Item $src (Join-Path $out 'vibe_Frank_1.3_s777_emo.wav') -Force; L "OK -> vibe_Frank_1.3_s777_emo.wav" } else { L "MISS emo" }

L "restoring TabbyAPI"
schtasks /Change /TN "TabbyWatchdog" /ENABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 2
schtasks /Run /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 38
try { L ("TabbyAPI :5000 HTTP " + (Invoke-WebRequest -Uri "http://127.0.0.1:5000/v1/models" -TimeoutSec 8 -UseBasicParsing).StatusCode) } catch { L "TabbyAPI warming/down" }
L "ALLDONE"
