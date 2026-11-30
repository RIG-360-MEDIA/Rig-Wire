p = r"C:\Users\sshuser\VibeVoice\demo\inference_from_file.py"
s = open(p, encoding="utf-8").read()
old = 'attn_impl_primary = "flash_attention_2"'
if 'attn_impl_primary = "sdpa"  # patched cuda' in s:
    print("already patched")
elif old in s:
    s = s.replace(old, 'attn_impl_primary = "sdpa"  # patched cuda (no flash-attn on Windows)', 1)
    open(p, "w", encoding="utf-8").write(s); print("patched cuda attn -> sdpa")
else:
    print("FATAL anchor not found")
