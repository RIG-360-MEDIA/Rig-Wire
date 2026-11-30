"=== conda envs ==="
& "$env:USERPROFILE\miniconda3\Scripts\conda.exe" env list 2>&1 | Out-String
"=== torch+cuda in wav2lip env? ==="
& "$env:USERPROFILE\miniconda3\envs\wav2lip\python.exe" -c "import torch;print('torch',torch.__version__,'cuda',torch.cuda.is_available(),torch.version.cuda)" 2>&1 | Out-String
"=== chatterbox / tts venvs present? ==="
Get-ChildItem -Path C:\Users\sshuser -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match "chatter|tts|vibe|higgs|voice" } | Select-Object -ExpandProperty FullName
"=== existing tts_ab dir? ==="
Test-Path C:\Users\sshuser\tts_ab
