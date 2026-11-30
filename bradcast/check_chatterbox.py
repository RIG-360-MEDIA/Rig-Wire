from chatterbox.tts import ChatterboxTTS
import inspect

model = ChatterboxTTS.from_pretrained(device='cuda')

# Check generate() signature
print("=== generate() signature ===")
print(inspect.signature(model.generate))

# Check if there are any built-in voices
print("\n=== model attributes ===")
attrs = [a for a in dir(model) if not a.startswith('_')]
print(attrs)

# Try generating WITHOUT reference audio
print("\n=== Testing without reference audio ===")
try:
    import torchaudio
    wav = model.generate("Hello, I am a test voice.", exaggeration=0.5)
    torchaudio.save("C:/Users/sshuser/chatterbox_noref.wav", wav, model.sr)
    print("Success -> chatterbox_noref.wav")
except Exception as e:
    print(f"Failed: {e}")
