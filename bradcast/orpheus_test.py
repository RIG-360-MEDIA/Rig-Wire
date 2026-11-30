import torch
from orpheus_tts import OrpheusTTS

tts = OrpheusTTS()

# Test with broadcast-style text using emotion tags
text = (
    "<excited>Rig World Brief. I'm Rohit Gandhi.</excited> "
    "Four rebel Shiv Sena members are set to meet Uddhav Thackeray today — "
    "marking the second major split in the party within four years. "
    "<emphasis>This could reshape Maharashtra's political landscape entirely.</emphasis> "
    "Stay with us."
)

# Use best available male voice
audio = tts.generate(text, voice="dan")

import soundfile as sf
sf.write("orpheus_test_out.wav", audio, 24000)
print("Done -> orpheus_test_out.wav")
