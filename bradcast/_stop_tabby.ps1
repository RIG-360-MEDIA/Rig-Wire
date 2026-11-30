"=== disabling watchdog so it does not auto-revive during test ==="
schtasks /Change /TN "TabbyWatchdog" /DISABLE 2>&1 | Out-String
schtasks /End /TN "TabbyWatchdog" 2>&1 | Out-String
"=== ending TabbyServe ==="
schtasks /End /TN "TabbyServe" 2>&1 | Out-String
Start-Sleep -Seconds 8
"=== remaining python procs ==="
Get-CimInstance Win32_Process | Where-Object { $_.Name -eq "python.exe" } | ForEach-Object { "PID=" + $_.ProcessId + " :: " + $_.CommandLine }
"=== TabbyServe state ==="
(Get-ScheduledTask -TaskName "TabbyServe").State
"=== GPU now ==="
nvidia-smi --query-gpu=memory.total,memory.used,memory.free --format=csv,noheader
"=== tabby still answering on :5000? (should fail) ==="
try { (Invoke-WebRequest -Uri "http://127.0.0.1:5000/v1/models" -TimeoutSec 5 -UseBasicParsing).StatusCode } catch { "DOWN: " + $_.Exception.Message.Substring(0,[Math]::Min(60,$_.Exception.Message.Length)) }
