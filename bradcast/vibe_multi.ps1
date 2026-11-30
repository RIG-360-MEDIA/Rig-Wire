$ErrorActionPreference = 'Continue'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONUTF8 = '1'
$log = 'C:\Users\sshuser\tts_ab\vibe.log'
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); ("$t  $m") | Tee-Object -FilePath $log -Append }
$conda = 'C:\Users\sshuser\miniconda3\Scripts\conda.exe'
$flat = 'C:\Users\sshuser\tts_ab\vibe_multi'
New-Item -ItemType Directory -Force -Path $flat | Out-Null
Get-ChildItem "$flat\*.wav" -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue

L "stopping TabbyAPI to free GPU"
schtasks /Change /TN "TabbyWatchdog" /DISABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyWatchdog" 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 8
L ("GPU free: " + (nvidia-smi --query-gpu=memory.free --format=csv,noheader))

Set-Location C:\Users\sshuser\VibeVoice
foreach ($voice in @("Carter", "Samuel")) {
    foreach ($cfg in @("1.3", "1.6", "1.9")) {
        $od = "C:\Users\sshuser\tts_ab\vibe_multi\${voice}_${cfg}"
        New-Item -ItemType Directory -Force -Path $od | Out-Null
        L "GEN voice=$voice cfg=$cfg"
        & $conda run --no-capture-output -n vibe python demo/inference_from_file.py --model_path vibevoice/VibeVoice-1.5B --txt_path C:\Users\sshuser\script_vibe.txt --speaker_names $voice --cfg_scale $cfg --output_dir $od --device cuda 2>&1 |
            Select-String -Pattern "Audio duration|RTF|Saved output|Error|Traceback" | ForEach-Object { L $_.Line.Trim() }
        $src = Join-Path $od "script_vibe_generated.wav"
        $dst = Join-Path $flat ("vibe_${voice}_cfg${cfg}.wav")
        if (Test-Path $src) { Copy-Item $src $dst -Force; L ("  -> " + $dst + " " + [math]::Round((Get-Item $dst).Length/1MB,2) + " MB") }
        else { L "  -> NO WAV for $voice $cfg" }
    }
}

L "restoring TabbyAPI (always)"
schtasks /Change /TN "TabbyWatchdog" /ENABLE 2>&1 | Out-Null
schtasks /End /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 2
schtasks /Run /TN "TabbyServe" 2>&1 | Out-Null
Start-Sleep -Seconds 38
try { L ("TabbyAPI :5000 HTTP " + (Invoke-WebRequest -Uri "http://127.0.0.1:5000/v1/models" -TimeoutSec 8 -UseBasicParsing).StatusCode) } catch { L "TabbyAPI warming/down" }
"--- results ---"
Get-ChildItem "$flat\*.wav" | Select-Object Name,@{n="MB";e={[math]::Round($_.Length/1MB,2)}} | Format-Table -Auto | Out-String | ForEach-Object { L $_ }
L "ALLDONE"
