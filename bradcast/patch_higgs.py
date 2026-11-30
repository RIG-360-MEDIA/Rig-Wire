p = r"C:\Users\sshuser\higgs-audio\boson_multimodal\audio_processing\higgs_audio_tokenizer.py"
s = open(p, encoding="utf-8").read()
changed = []

# Patch A: filter unknown config kwargs before constructing the tokenizer
a_old = "    config = json.load(open(config_path))\n    model = HiggsAudioTokenizer(\n"
a_new = (
    "    config = json.load(open(config_path))\n"
    "    import inspect as _inspect\n"
    "    _allowed = set(_inspect.signature(HiggsAudioTokenizer.__init__).parameters) - {\"self\", \"device\"}\n"
    "    config = {k: v for k, v in config.items() if k in _allowed}\n"
    "    model = HiggsAudioTokenizer(\n"
)
if "_allowed = set(_inspect" in s:
    changed.append("A already")
elif a_old in s:
    s = s.replace(a_old, a_new); changed.append("A ok")
else:
    changed.append("A ANCHOR-MISS")

# Patch B1: fall back to model.safetensors when model.pth is absent
b1_old = '    model_path = os.path.join(tokenizer_path, "model.pth")\n'
b1_new = (
    '    model_path = os.path.join(tokenizer_path, "model.pth")\n'
    '    if not os.path.exists(model_path):\n'
    '        model_path = os.path.join(tokenizer_path, "model.safetensors")\n'
)
if "model.safetensors" in s:
    changed.append("B1 already")
elif b1_old in s:
    s = s.replace(b1_old, b1_new); changed.append("B1 ok")
else:
    changed.append("B1 ANCHOR-MISS")

# Patch B2: load safetensors via safetensors.torch.load_file
b2_old = "    parameter_dict = torch.load(model_path, map_location=device)\n"
b2_new = (
    "    if model_path.endswith(\".safetensors\"):\n"
    "        from safetensors.torch import load_file as _load_file\n"
    "        parameter_dict = _load_file(model_path, device=(device if isinstance(device, str) else \"cpu\"))\n"
    "    else:\n"
    "        parameter_dict = torch.load(model_path, map_location=device)\n"
)
if "_load_file(model_path" in s:
    changed.append("B2 already")
elif b2_old in s:
    s = s.replace(b2_old, b2_new); changed.append("B2 ok")
else:
    changed.append("B2 ANCHOR-MISS")

open(p, "w", encoding="utf-8").write(s)
print("PATCH:", " | ".join(changed))
