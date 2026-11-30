$ErrorActionPreference = 'Continue'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONUTF8 = '1'
$log = 'C:\Users\sshuser\tts_ab\higgs.log'
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); ("$t  $m") | Tee-Object -FilePath $log -Append }
$conda = 'C:\Users\sshuser\miniconda3\Scripts\conda.exe'

L "PHASE1 installing fork-pinned deps into higgs env (transformers==4.45.2, bitsandbytes)"
& $conda run --no-capture-output -n higgs python -m pip install "transformers==4.45.2" bitsandbytes 2>&1 | Select-Object -Last 5 | ForEach-Object { L $_ }

L "PHASE1 import check from app/ (no GPU)"
Set-Location C:\Users\sshuser\higgs-ui\app
& $conda run --no-capture-output -n higgs python -c "import sys; sys.path.insert(0,'.'); import higgs_audio; from higgs_audio.data_types import ChatMLSample, Message; from optimized_serve_engine import OptimizedHiggsAudioServeEngine; import bitsandbytes, transformers; print('IMPORTS_OK bnb', bitsandbytes.__version__, 'tf', transformers.__version__)" 2>&1 | ForEach-Object { L $_ }
L "PHASE1 done"
