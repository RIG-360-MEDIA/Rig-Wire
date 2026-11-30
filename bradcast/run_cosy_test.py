import os, sys, traceback
sys.path.append('third_party/Matcha-TTS')

MD = 'pretrained_models/CosyVoice2-0.5B'
OUT = r'C:\Users\sshuser\tts_ab'
os.makedirs(OUT, exist_ok=True)

try:
    have = os.path.exists(os.path.join(MD, 'llm.pt')) or os.path.exists(os.path.join(MD, 'cosyvoice2.yaml'))
    if not have:
        print('[dl] downloading CosyVoice2-0.5B (~1-2GB)...', flush=True)
        from modelscope import snapshot_download
        snapshot_download('iic/CosyVoice2-0.5B', local_dir=MD)
    print('[dl] model ready', flush=True)

    from cosyvoice.cli.cosyvoice import AutoModel
    import torchaudio
    cosy = AutoModel(model_dir=MD)
    print('[load] model loaded; sr=%d' % cosy.sample_rate, flush=True)

    text = ("<|en|>This is Rig World Brief — the nine o'clock news. I am Rohit Gandhi. "
            "Our lead tonight: negotiators in Geneva have reached a fragile ceasefire — "
            "and already, both sides are testing its limits. The deal came after eleven hours of talks. "
            "It holds, for now. On the economic front — markets in Mumbai closed sharply higher, "
            "lifted by a surprise cut in lending rates. And in sport — a stunning finish in the final over "
            "hands the title to the underdogs. Those stories — and more — after this.")

    n = 0
    for i, j in enumerate(cosy.inference_cross_lingual(text, './asset/cross_lingual_prompt.wav', stream=False)):
        p = os.path.join(OUT, 'out_cosy_%d.wav' % i)
        torchaudio.save(p, j['tts_speech'], cosy.sample_rate)
        print('[tts] wrote %s' % p, flush=True)
        n += 1
    print('[done] segments=%d' % n, flush=True)
except Exception:
    traceback.print_exc()
    print('[FAILED]', flush=True)
    sys.exit(1)
