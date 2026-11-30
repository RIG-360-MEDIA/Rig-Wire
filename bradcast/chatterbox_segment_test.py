import torchaudio
import torch
import subprocess
import os
from chatterbox.tts import ChatterboxTTS

model = ChatterboxTTS.from_pretrained(device='cuda')
REF = 'C:/Users/sshuser/rohit_ref_denoised.wav'
OUT_DIR = 'C:/Users/sshuser/segments'
os.makedirs(OUT_DIR, exist_ok=True)

def speak(text, filename, exaggeration=0.60, cfg_weight=0.60):
    print(f"  Generating: {filename}")
    wav = model.generate(
        text,
        audio_prompt_path=REF,
        exaggeration=exaggeration,
        cfg_weight=cfg_weight,
    )
    raw = f"{OUT_DIR}/{filename}_raw.wav"
    final = f"{OUT_DIR}/{filename}.wav"
    torchaudio.save(raw, wav, model.sr)
    subprocess.run([
        'ffmpeg', '-i', raw,
        '-af', 'atempo=0.85,loudnorm=I=-11:TP=-1:LRA=9',
        final, '-y', '-loglevel', 'error'
    ])
    os.remove(raw)
    print(f"  Done -> {final}")

# Key principle: short fragments, hard stops, rhythm that BUILDS.
# Chatterbox follows punctuation rhythm — dashes and short sentences = energy.

hook = (
    "A government minister — at the highest table of power — "
    "caught funding the rebels trying to bring him down. "
    "Not a thriller. Not a film. "
    "This happened. Today."
)

station_id = (
    "I'm Rohit Gandhi. "
    "This is Rig World Brief. "
    "Let's go."
)

headlines = (
    "This hour — "
    "India's ruling coalition cracks. Four lawmakers jump ship in Maharashtra. "
    "Russia bleeds — fourteen hundred soldiers lost. In a single day. "
    "South Korea knocks on the G7's door. "
    "And a goalkeeper nobody had heard of — fifteen saves — stops a giant. "
    "Stay close."
)

scene = (
    "The call came at midnight. "
    "Four Shiv Sena lawmakers — sitting members, senior voices — "
    "quietly left their party group "
    "and called the one man their party spent three years trying to destroy. "
    "Uddhav Thackeray. "
    "He picked up."
)

context = (
    "This is Maharashtra's second crack in four years. "
    "The first split — twenty twenty-two — handed the state to a rival faction. "
    "Since then — two Shiv Senas. "
    "Fighting in court. On the streets. In every election. "
    "The symbol, the name, the history — all contested. "
    "All bitter."
)

turn = (
    "Here is what makes today different. "
    "These are not junior members hedging bets. "
    "These four — voted against Thackeray in twenty twenty-two. "
    "Called him out of touch. Celebrated his fall. "
    "And now — they want back in. "
    "That tells you exactly where the power in Maharashtra is moving."
)

implication = (
    "If Thackeray takes them — and that is still an if — "
    "the assembly balance tips. "
    "A coalition that looked unshakeable six months ago "
    "may be scrambling for numbers by the weekend. "
    "Maharashtra — India's richest state — "
    "heading for its third political earthquake in four years. "
    "Watch. This. One."
)

signpost = (
    "Coming up — "
    "one goalkeeper. Fifteen saves. Ninety minutes. "
    "The biggest upset in FIFA qualifying — you have not heard this story yet."
)

mid_reset = (
    "Rig World Brief. I'm Rohit Gandhi. "
    "We're halfway through. Don't go anywhere."
)

segments = [
    (hook,        "01_hook",        0.63),
    (station_id,  "02_station_id",  0.58),
    (headlines,   "03_headlines",   0.61),
    (scene,       "04_scene",       0.60),
    (context,     "05_context",     0.58),
    (turn,        "06_turn",        0.62),
    (implication, "07_implication", 0.63),
    (signpost,    "08_signpost",    0.61),
    (mid_reset,   "09_mid_reset",   0.58),
]

print(f"Generating {len(segments)} segments...\n")
for text, name, exag in segments:
    speak(text, name, exaggeration=exag)

print("\nAll done.")
