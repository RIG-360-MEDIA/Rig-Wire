#!/bin/bash
S=/root/bradcast/frank_all/vibe_Frank_1.3_s777.wav
mkdir -p /root/bradcast/s777_opt
SR=$(ffprobe -v error -select_streams a:0 -show_entries stream=sample_rate -of csv=p=0 "$S")
echo "src sr=$SR"

# A: weight plus density, natural pitch
ffmpeg -y -loglevel error -i "$S" -af "bass=g=5:f=110,equalizer=f=220:t=q:w=1.2:g=3,equalizer=f=4500:t=q:w=2:g=-2,acompressor=threshold=-20dB:ratio=4:attack=8:release=140:makeup=3,loudnorm=I=-14:TP=-1.5:LRA=9" /root/bradcast/s777_opt/s777_heavyA.wav

# B: deeper pitch minus 4 percent plus heavier low end
ffmpeg -y -loglevel error -i "$S" -af "asetrate=${SR}*0.96,aresample=${SR},atempo=1.041667,bass=g=7:f=105,equalizer=f=200:t=q:w=1.2:g=3,acompressor=threshold=-20dB:ratio=4:attack=8:release=140:makeup=3,loudnorm=I=-14:TP=-1.5:LRA=9" /root/bradcast/s777_opt/s777_heavyB.wav

# C: dense dramatic, pitch minus 3 percent, hard compression, presence
ffmpeg -y -loglevel error -i "$S" -af "asetrate=${SR}*0.97,aresample=${SR},atempo=1.030928,bass=g=6:f=110,equalizer=f=2500:t=q:w=2:g=2,acompressor=threshold=-24dB:ratio=6:attack=5:release=120:makeup=4,loudnorm=I=-13:TP=-1.5:LRA=8" /root/bradcast/s777_opt/s777_denseC.wav

echo "done:"
ls -1 /root/bradcast/s777_opt/
