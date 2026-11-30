import os, sys, traceback
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE); sys.path.insert(0, HERE)

MODEL = "bosonai/higgs-audio-v2-generation-3B-base"
TOK = "bosonai/higgs-audio-v2-tokenizer"
OUT = r"C:\Users\sshuser\tts_ab\out_higgs.wav"
SYS_PROMPT = (
    "Generate audio following instruction.\n\n"
    "<|scene_desc_start|>\n"
    "Audio is an international radio news bulletin, read by a single professional male news anchor "
    "in a quiet studio. Clear, crisp, authoritative, engaged delivery.\n"
    "<|scene_desc_end|>"
)

try:
    from higgs_audio.serve.serve_engine import HiggsAudioServeEngine
    from higgs_audio.data_types import ChatMLSample, Message
    # fork bug: modeling code uses `"key" in config` but HiggsAudioConfig has no __contains__
    from higgs_audio.model.configuration_higgs_audio import HiggsAudioConfig as _Cfg
    if "__contains__" not in _Cfg.__dict__:
        _Cfg.__contains__ = lambda self, k: hasattr(self, k)

    eng = HiggsAudioServeEngine(
        model_name_or_path=MODEL,
        audio_tokenizer_name_or_path=TOK,
        device="cuda",
        torch_dtype="bfloat16",
        kv_cache_lengths=[1024, 2048],   # small -> fits 12GB; our clip is ~80 words
    )
    print("[higgs] engine ready (bf16)", flush=True)

    text = open(r"C:\Users\sshuser\tts_ab\script.txt", encoding="utf-8").read().strip()
    resp = eng.generate(
        chat_ml_sample=ChatMLSample(messages=[
            Message(role="system", content=SYS_PROMPT),
            Message(role="user", content=text),
        ]),
        max_new_tokens=2048,
        temperature=0.3,
        top_p=0.95,
        ras_win_len=7,
        ras_win_max_num_repeat=2,
    )
    if resp.audio is None:
        raise RuntimeError("response.audio is None")
    sf.write(OUT, resp.audio, resp.sampling_rate or 24000)
    print("[higgs] WROTE %s sr=%s samples=%d" % (OUT, resp.sampling_rate, len(resp.audio)), flush=True)
except Exception:
    traceback.print_exc(); print("[FAILED]", flush=True); sys.exit(1)
