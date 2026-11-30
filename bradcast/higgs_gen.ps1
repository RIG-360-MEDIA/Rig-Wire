$ErrorActionPreference = 'Continue'
$env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONUTF8 = '1'
$log = 'C:\Users\sshuser\tts_ab\higgs.log'
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); ("$t  $m") | Tee-Object -FilePath $log -Append }
$conda = 'C:\Users\sshuser\miniconda3\Scripts\conda.exe'

L "installing requirements.txt deps (torch already cu124 -> will be skipped)"
& $conda run --no-capture-output -n higgs python -m pip install -r C:\Users\sshuser\higgs-audio\requirements.txt 2>&1 | Select-Object -Last 6 | ForEach-Object { L $_ }

L "verify imports"
& $conda run --no-capture-output -n higgs python -c "import click,transformers,torch;print('click ok | transformers',transformers.__version__,'| cuda',torch.cuda.is_available())" 2>&1 | ForEach-Object { L $_ }

L "GENERATION start (downloads ~6-8GB model on first run; voice=en_man)"
Set-Location C:\Users\sshuser\higgs-audio
& $conda run --no-capture-output -n higgs python examples/generation.py --transcript C:\Users\sshuser\tts_ab\script.txt --ref_audio en_man --temperature 0.3 --out_path C:\Users\sshuser\tts_ab\out_higgs.wav 2>&1 | ForEach-Object { L $_ }
L "GENERATION exit=$LASTEXITCODE"

if (Test-Path C:\Users\sshuser\tts_ab\out_higgs.wav) { $f = Get-Item C:\Users\sshuser\tts_ab\out_higgs.wav; L ("RESULT out_higgs.wav " + [math]::Round($f.Length/1MB,2) + " MB") }
else { L "RESULT: no output wav" }
L "ALLDONE"
