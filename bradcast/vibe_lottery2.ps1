$ErrorActionPreference = 'Continue'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONUTF8 = '1'
$log = 'C:\Users\sshuser\tts_ab\vibe.log'
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); ("$t  $m") | Tee-Object -FilePath $log -Append }
$conda = 'C:\Users\sshuser\miniconda3\Scripts\conda.exe'
$out = 'C:\Users\sshuser\tts_ab\vibe_out'
$src = Join-Path $out 'script_vibe_generated.wav'
$v = 'Frank'

# (cfg, seed) pairs: 16 fresh seeds at 1.3 + two micro-cfg variants at the winning seed 777
$combos = @(
    @('1.3','1'),@('1.3','3'),@('1.3','5'),@('1.3','11'),@('1.3','17'),@('1.3','23'),
    @('1.3','55'),@('1.3','101'),@('1.3','200'),@('1.3','333'),@('1.3','500'),@('1.3','888'),
    @('1.3','1234'),@('1.3','4096'),@('1.3','5150'),@('1.3','9999'),
    @('1.25','777'),@('1.35','777')
)

L "stopping TabbyAPI (lottery2: $($combos.Count) takes)"
schtasks /Change /TN "TabbyWatchdog" /DISABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyWatchdog" 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 8

Set-Location C:\Users\sshuser\VibeVoice
foreach ($c in $combos) {
    $cfg = $c[0]; $s = $c[1]
    $dst = Join-Path $out ("vibe_{0}_{1}_s{2}.wav" -f $v, $cfg, $s)
    L "=== GEN cfg=$cfg seed=$s ==="
    if (Test-Path $src) { Remove-Item $src -Force -ErrorAction SilentlyContinue }
    & $conda run --no-capture-output -n vibe python demo/inference_from_file.py --model_path vibevoice/VibeVoice-1.5B --txt_path C:\Users\sshuser\script_vibe.txt --speaker_names $v --cfg_scale $cfg --output_dir $out --device cuda --seed $s 2>&1 | Select-String -Pattern "Audio duration|Saved output|Error|Traceback" | ForEach-Object { L $_.Line.Trim() }
    if (Test-Path $src) { Move-Item $src $dst -Force; L ("OK -> " + (Split-Path $dst -Leaf)) } else { L "MISS cfg=$cfg seed=$s" }
}

L "restoring TabbyAPI"
schtasks /Change /TN "TabbyWatchdog" /ENABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 2
schtasks /Run /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 38
try { L ("TabbyAPI :5000 HTTP " + (Invoke-WebRequest -Uri "http://127.0.0.1:5000/v1/models" -TimeoutSec 8 -UseBasicParsing).StatusCode) } catch { L "TabbyAPI warming/down" }
L ("=== DONE, total Frank takes: " + (Get-ChildItem "$out\vibe_Frank_*.wav").Count + " ===")
L "ALLDONE"
