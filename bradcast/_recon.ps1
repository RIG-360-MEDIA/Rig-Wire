Get-CimInstance Win32_Process | Where-Object { $_.Name -eq "python.exe" } | ForEach-Object { "PID=" + $_.ProcessId + " :: " + $_.CommandLine }
"---GPU---"
nvidia-smi --query-gpu=memory.total,memory.used,memory.free --format=csv,noheader
