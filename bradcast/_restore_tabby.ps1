"=== re-enabling watchdog ==="
schtasks /Change /TN "TabbyWatchdog" /ENABLE 2>&1 | Out-String
"=== starting TabbyServe ==="
schtasks /Run /TN "TabbyServe" 2>&1 | Out-String
Start-Sleep -Seconds 25
"=== TabbyServe state ==="
(Get-ScheduledTask -TaskName "TabbyServe").State
"=== :5000 answering again? ==="
try { "HTTP " + (Invoke-WebRequest -Uri "http://127.0.0.1:5000/v1/models" -TimeoutSec 8 -UseBasicParsing).StatusCode } catch { "STILL DOWN: " + $_.Exception.Message.Substring(0,[Math]::Min(70,$_.Exception.Message.Length)) }
"=== GPU ==="
nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader
