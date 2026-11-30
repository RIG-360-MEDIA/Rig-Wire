#!/usr/bin/env python3
"""Fix Windows backslash paths in wav_list.txt to Linux forward-slash paths."""
import sys, re

local = sys.argv[1]          # e.g. /root/broadcasts/wavs/rig_20260623_0236
src   = local + "/wav_list.txt"

with open(src, "rb") as f:
    raw = f.read().decode("utf-8", errors="replace")

lines = raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")
fixed = []
for line in lines:
    line = line.strip()
    if not line:
        continue
    # Windows backslash → forward slash (two forms: double-escaped and single)
    line = line.replace("\\\\", "/")
    line = line.replace("\\", "/")
    # Replace Windows drive prefix with local Linux path
    line = re.sub(r"C:/Users/sshuser/broadcast_wavs/rig_[0-9_]+", local, line)
    fixed.append(line)

with open(src, "w") as f:
    f.write("\n".join(fixed) + "\n")

print(f"Fixed {len(fixed)} paths")
for l in fixed[:3]:
    print(" ", l)
