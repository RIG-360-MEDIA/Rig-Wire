$ErrorActionPreference = 'Continue'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONUTF8 = '1'
$log = 'C:\Users\sshuser\tts_ab\higgs2.log'
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); ("$t  $m") | Tee-Object -FilePath $log -Append }
$conda = 'C:\Users\sshuser\miniconda3\Scripts\conda.exe'

L "creating env higgstts (py3.10)"
& $conda create -y -n higgstts python=3.10 2>&1 | Select-Object -Last 2 | ForEach-Object { L $_ }

L "installing CUDA torch (cu124)"
& $conda run --no-capture-output -n higgstts python -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124 2>&1 | Select-Object -Last 2 | ForEach-Object { L $_ }

L "installing transformers>=5.3.0 + accelerate + audio deps"
& $conda run --no-capture-output -n higgstts python -m pip install "transformers>=5.3.0" accelerate soundfile librosa 2>&1 | Select-Object -Last 4 | ForEach-Object { L $_ }

L "import check: HiggsAudioV2ForConditionalGeneration + AutoProcessor"
& $conda run --no-capture-output -n higgstts python -c "import transformers; from transformers import AutoProcessor, HiggsAudioV2ForConditionalGeneration; import torch; print('IMPORTS_OK tf', transformers.__version__, 'cuda', torch.cuda.is_available())" 2>&1 | ForEach-Object { L $_ }
L "PHASE1 done"
