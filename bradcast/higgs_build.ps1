$ErrorActionPreference = 'Continue'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'
$log = 'C:\Users\sshuser\tts_ab\higgs.log'
New-Item -ItemType Directory -Force -Path 'C:\Users\sshuser\tts_ab' | Out-Null
Set-Content -Path $log -Value '' -Encoding UTF8
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); ("$t  $m") | Tee-Object -FilePath $log -Append }

$conda = 'C:\Users\sshuser\miniconda3\Scripts\conda.exe'
$txt = 'C:\Users\sshuser\tts_ab\script.txt'
$out = 'C:\Users\sshuser\tts_ab\out_higgs.wav'

@'
This is Rig World Brief — the nine o'clock news. I am Rohit Gandhi. Our lead tonight: negotiators in Geneva have reached a fragile ceasefire — and already, both sides are testing its limits. The deal came after eleven hours of talks. It holds, for now. On the economic front — markets in Mumbai closed sharply higher, lifted by a surprise cut in lending rates. And in sport — a stunning finish in the final over hands the title to the underdogs. Those stories — and more — after this.
'@ | Set-Content -Encoding UTF8 -Path $txt
L "transcript written"

L "creating conda env higgs (ok if it already exists)"
& $conda create -y -n higgs python=3.10 2>&1 | Select-Object -Last 2 | ForEach-Object { L $_ }

L "installing CUDA torch (cu124) FIRST so deps do not pull CPU torch"
& $conda run --no-capture-output -n higgs python -m pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124 2>&1 | Select-Object -Last 3 | ForEach-Object { L $_ }

L "pip install -e higgs-audio (boson_multimodal + deps)"
& $conda run --no-capture-output -n higgs python -m pip install -e C:\Users\sshuser\higgs-audio 2>&1 | Select-Object -Last 4 | ForEach-Object { L $_ }

L "verify torch cuda in env"
& $conda run --no-capture-output -n higgs python -c "import torch;print('torch',torch.__version__,'cuda',torch.cuda.is_available())" 2>&1 | ForEach-Object { L $_ }

L "GENERATION start (downloads ~6-8GB model on first run; voice=en_man)"
Set-Location C:\Users\sshuser\higgs-audio
& $conda run --no-capture-output -n higgs python examples/generation.py --transcript $txt --ref_audio en_man --temperature 0.3 --out_path $out 2>&1 | ForEach-Object { L $_ }
L "GENERATION exit code=$LASTEXITCODE"

if (Test-Path $out) { $f = Get-Item $out; L ("RESULT out_higgs.wav " + [math]::Round($f.Length/1MB,2) + " MB") }
else { L "RESULT: no output wav produced" }
L "ALLDONE"
