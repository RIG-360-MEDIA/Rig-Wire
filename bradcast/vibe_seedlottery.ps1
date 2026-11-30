$ErrorActionPreference = 'Continue'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONUTF8 = '1'
$log = 'C:\Users\sshuser\tts_ab\vibe.log'
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); ("$t  $m") | Tee-Object -FilePath $log -Append }
$conda = 'C:\Users\sshuser\miniconda3\Scripts\conda.exe'
$out = 'C:\Users\sshuser\tts_ab\vibe_out'
$src = Join-Path $out 'script_vibe_generated.wav'
$seeds = @('7', '42', '99', '123', '256', '777', '2024', '31337')
$v = 'Frank'; $cfg = '1.3'

L "stopping TabbyAPI (seed lottery: $v cfg $cfg x $($seeds.Count) seeds)"
schtasks /Change /TN "TabbyWatchdog" /DISABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyWatchdog" 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 8

Set-Location C:\Users\sshuser\VibeVoice
foreach ($s in $seeds) {
    $dst = Join-Path $out ("vibe_{0}_{1}_s{2}.wav" -f $v, $cfg, $s)
    L "=== GEN $v cfg=$cfg seed=$s ==="
    if (Test-Path $src) { Remove-Item $src -Force -ErrorAction SilentlyContinue }
    & $conda run --no-capture-output -n vibe python demo/inference_from_file.py --model_path vibevoice/VibeVoice-1.5B --txt_path C:\Users\sshuser\script_vibe.txt --speaker_names $v --cfg_scale $cfg --output_dir $out --device cuda --seed $s 2>&1 | Select-String -Pattern "Audio duration|Saved output|Error|Traceback" | ForEach-Object { L $_.Line.Trim() }
    if (Test-Path $src) { Move-Item $src $dst -Force; L ("OK -> " + (Split-Path $dst -Leaf)) } else { L "MISS seed $s" }
}

L "restoring TabbyAPI"
schtasks /Change /TN "TabbyWatchdog" /ENABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 2
schtasks /Run /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 38
try { L ("TabbyAPI :5000 HTTP " + (Invoke-WebRequest -Uri "http://127.0.0.1:5000/v1/models" -TimeoutSec 8 -UseBasicParsing).StatusCode) } catch { L "TabbyAPI warming/down" }
L "=== SEED LOTTERY OUTPUTS ==="
Get-ChildItem "$out\vibe_Frank_1.3_s*.wav" | ForEach-Object { L ($_.Name + "  " + [math]::Round($_.Length/1MB,2) + " MB") }
L "ALLDONE"
