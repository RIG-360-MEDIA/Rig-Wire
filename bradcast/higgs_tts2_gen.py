import os, sys, traceback

MODEL = "bosonai/higgs-tts-2-3b-base"
OUT = r"C:\Users\sshuser\tts_ab\out_higgs.wav"
SCENE = ("Audio is a lively, expressive radio news broadcast by a charismatic male presenter. "
         "Animated and engaged delivery with dynamic pitch, strong emotional emphasis, varied "
         "pacing, and natural energy — not flat or monotone.")
SYSTEM = ("You are an AI assistant designed to convert text into speech.\n"
          "If the user's message includes a [SPEAKER*] tag, do not read out the tag and "
          "generate speech for the following text, using the specified voice.\n"
          "If no speaker tag is present, select a suitable voice on your own.")

try:
    import torch
    from transformers import AutoProcessor, HiggsAudioV2ForConditionalGeneration, BitsAndBytesConfig

    processor = AutoProcessor.from_pretrained(MODEL)
    # 8-bit the big text LLM (fits 12GB), but keep AUDIO modules full precision for fidelity
    bnb = BitsAndBytesConfig(
        load_in_8bit=True,
        llm_int8_skip_modules=["audio_tower", "audio_encoder_proj",
                               "audio_decoder_proj", "audio_codebook_embeddings"],
    )
    model = HiggsAudioV2ForConditionalGeneration.from_pretrained(
        MODEL, device_map="auto", quantization_config=bnb,
    )
    print("[higgs] model+processor loaded", flush=True)

    text = open(r"C:\Users\sshuser\tts_ab\script.txt", encoding="utf-8").read().strip()
    conversation = [
        {"role": "system", "content": [{"type": "text", "text": SYSTEM}]},
        {"role": "scene", "content": [{"type": "text", "text": SCENE}]},
        {"role": "user", "content": [{"type": "text", "text": text}]},
    ]
    inputs = processor.apply_chat_template(
        conversation, add_generation_prompt=True, tokenize=True,
        return_dict=True, sampling_rate=24000, return_tensors="pt",
    ).to(model.device)

    outputs = model.generate(
        **inputs, max_new_tokens=3000,
        do_sample=True, temperature=0.9, top_p=0.95, top_k=50,
    )
    # processor's audio codec decoder lives on CPU; move tokens off cuda to match
    outputs = outputs.to("cpu")
    try:
        processor.audio_tokenizer.to("cpu")
    except Exception:
        pass
    decoded = processor.batch_decode(outputs)
    processor.save_audio(decoded, OUT)
    print("[higgs] WROTE %s" % OUT, flush=True)
except Exception:
    traceback.print_exc(); print("[FAILED]", flush=True); sys.exit(1)
