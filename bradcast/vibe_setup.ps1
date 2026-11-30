$ErrorActionPreference = 'Continue'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONUTF8 = '1'
$log = 'C:\Users\sshuser\tts_ab\vibe.log'
New-Item -ItemType Directory -Force -Path 'C:\Users\sshuser\tts_ab\vibe_out' | Out-Null
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); ("$t  $m") | Tee-Object -FilePath $log -Append }
$conda = 'C:\Users\sshuser\miniconda3\Scripts\conda.exe'

L "patch cuda attn -> sdpa"
& "C:\Users\sshuser\miniconda3\python.exe" C:\Users\sshuser\patch_vibe.py 2>&1 | ForEach-Object { L $_ }

L "create env vibe (py3.10)"
& $conda create -y -n vibe python=3.10 2>&1 | Select-Object -Last 2 | ForEach-Object { L $_ }

L "install CUDA torch (cu124)"
& $conda run --no-capture-output -n vibe python -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124 2>&1 | Select-Object -Last 2 | ForEach-Object { L $_ }

L "pip install -e VibeVoice (transformers 4.51.3 + deps)"
& $conda run --no-capture-output -n vibe python -m pip install -e C:\Users\sshuser\VibeVoice 2>&1 | Select-Object -Last 4 | ForEach-Object { L $_ }

L "pre-download VibeVoice-1.5B (Tabby stays up, no GPU)"
& $conda run --no-capture-output -n vibe python C:\Users\sshuser\dl_vibe.py 2>&1 | Select-Object -Last 3 | ForEach-Object { L $_ }

L "import check"
& $conda run --no-capture-output -n vibe python -c "import torch,transformers; from vibevoice.modular.modeling_vibevoice_inference import VibeVoiceForConditionalGenerationInference; print('VIBE_OK tf', transformers.__version__, 'cuda', torch.cuda.is_available())" 2>&1 | ForEach-Object { L $_ }
L "SETUP done"
