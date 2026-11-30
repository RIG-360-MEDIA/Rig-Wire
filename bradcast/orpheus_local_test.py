import os
if not os.environ.get("HF_TOKEN"):
    raise SystemExit("Set HF_TOKEN in the environment")

import torch
import soundfile as sf
from transformers import AutoModelForCausalLM, AutoTokenizer
from snac import SNAC

print("Loading SNAC vocoder...")
snac_model = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval().to("cuda")

print("Loading Orpheus 3B model...")
model_name = "canopylabs/orpheus-3b-0.1-ft"
tokenizer = AutoTokenizer.from_pretrained(model_name, token=os.environ["HF_TOKEN"])
model = AutoModelForCausalLM.from_pretrained(
    model_name, dtype=torch.bfloat16, token=os.environ["HF_TOKEN"]
).to("cuda")
model.eval()
print("Model loaded.")

SLOT_BASES = [128257 + i * 4096 for i in range(7)]
SLOT_SIZE  = 4096

def extract_frames(token_ids):
    tagged = []
    for t in token_ids:
        for slot, base in enumerate(SLOT_BASES):
            if base <= t < base + SLOT_SIZE:
                tagged.append((slot, t - base))
                break

    frames = []
    i = 0
    while i < len(tagged):
        if tagged[i][0] != 0:
            i += 1
            continue
        frame = [tagged[i][1]]
        j = i + 1
        ok = True
        for expected in range(1, 7):
            if j < len(tagged) and tagged[j][0] == expected:
                frame.append(tagged[j][1])
                j += 1
            else:
                ok = False
                break
        if ok:
            frames.append(frame)
            i = j
        else:
            i += 1
    return frames

def frames_to_audio(frames):
    if not frames:
        return None
    c0 = [f[0] for f in frames]
    c1 = [code for f in frames for code in (f[1], f[2])]
    c2 = [code for f in frames for code in (f[3], f[4], f[5], f[6])]

    # Validate ranges
    print(f"c0 range: {min(c0)}-{max(c0)}, c1 range: {min(c1)}-{max(c1)}, c2 range: {min(c2)}-{max(c2)}")

    codes = [
        torch.tensor(c0, dtype=torch.long).unsqueeze(0).to("cuda"),
        torch.tensor(c1, dtype=torch.long).unsqueeze(0).to("cuda"),
        torch.tensor(c2, dtype=torch.long).unsqueeze(0).to("cuda"),
    ]
    with torch.no_grad():
        audio = snac_model.decode(codes)
    return audio.squeeze().cpu().float().numpy()

def generate(text, voice="dan"):
    # Use official Orpheus prompt format
    prompt = f"<|audio|>{voice}: {text}<|eot_id|>"
    inputs = tokenizer(prompt, return_tensors="pt").to("cuda")

    with torch.no_grad():
        output = model.generate(
            **inputs,
            max_new_tokens=1800,
            do_sample=True,
            temperature=0.6,
            top_p=0.95,
            repetition_penalty=1.1,
        )

    new_tokens = output[0][inputs["input_ids"].shape[1]:].tolist()
    print(f"Generated {len(new_tokens)} new tokens")
    frames = extract_frames(new_tokens)
    print(f"Valid frames: {len(frames)}")
    return frames_to_audio(frames)

# Plain text — no custom tags to test baseline quality
text = (
    "Rig World Brief. I am Rohit Gandhi. "
    "Four rebel Shiv Sena members are set to meet Uddhav Thackeray today, "
    "marking the second major split in the party within four years. "
    "This could reshape Maharashtra's political landscape entirely. "
    "Stay with us on Rig World Brief."
)

print("\nGenerating plain text test...")
audio = generate(text, voice="dan")

if audio is not None:
    sf.write("C:/Users/sshuser/orpheus_plain.wav", audio, 24000)
    print(f"Done -> orpheus_plain.wav  ({len(audio)/24000:.1f}s)")

# Now test with Orpheus's ACTUAL supported tags: <laugh> <sigh> <chuckle>
text_tagged = (
    "Rig World Brief. I am Rohit Gandhi. "
    "Four rebel Shiv Sena members are set to meet Uddhav Thackeray today — "
    "marking the second major split in the party within four years. "
    "This could reshape Maharashtra's political landscape entirely. "
    "Stay with us on Rig World Brief."
)

print("\nGenerating tagged test...")
audio2 = generate(text_tagged, voice="dan")

if audio2 is not None:
    sf.write("C:/Users/sshuser/orpheus_tagged.wav", audio2, 24000)
    print(f"Done -> orpheus_tagged.wav  ({len(audio2)/24000:.1f}s)")
