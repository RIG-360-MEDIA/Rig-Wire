"=== CosyVoice model dirs ==="
Get-ChildItem -Path C:\Users\sshuser\CosyVoice\pretrained_models -Directory -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name
"=== model weight files present? (CosyVoice2-0.5B) ==="
Get-ChildItem -Path C:\Users\sshuser\CosyVoice\pretrained_models\CosyVoice2-0.5B -ErrorAction SilentlyContinue | Select-Object Name,@{n="MB";e={[math]::Round($_.Length/1MB,1)}} | Format-Table -Auto
"=== cosyvoice env torch ==="
& "$env:USERPROFILE\miniconda3\envs\cosyvoice\python.exe" -c "import torch;print('torch',torch.__version__,'cuda',torch.cuda.is_available())" 2>&1 | Out-String
"=== example / inference scripts in repo root ==="
Get-ChildItem -Path C:\Users\sshuser\CosyVoice -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match "\.py$|\.ipynb$|\.bat$" } | Select-Object -ExpandProperty Name
"=== any prior sample wavs / asset prompt wavs ==="
Get-ChildItem -Path C:\Users\sshuser\CosyVoice\asset -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name
