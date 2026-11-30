import sys, os
os.chdir(r"C:\Users\sshuser\higgs-ui\app"); sys.path.insert(0, ".")
from higgs_audio.serve.serve_engine import HiggsAudioServeEngine
from higgs_audio.data_types import ChatMLSample, Message
import transformers, inspect
print("PLAIN_IMPORT_OK tf", transformers.__version__)
print("INIT:", str(inspect.signature(HiggsAudioServeEngine.__init__)))
print("GEN :", str(inspect.signature(HiggsAudioServeEngine.generate)))
