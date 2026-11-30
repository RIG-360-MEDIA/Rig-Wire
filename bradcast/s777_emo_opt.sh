#!/bin/bash
sshpass -p "$TRIJYA_PASS" scp -o StrictHostKeyChecking=no -o ConnectTimeout=15 "sshuser@$TRIJYA_IP:C:/Users/sshuser/tts_ab/vibe_out/vibe_Frank_1.3_s777_emo.wav" /root/bradcast/s777_opt/s777_emo.wav
S=/root/bradcast/s777_opt/s777_emo.wav
SR=$(ffprobe -v error -select_streams a:0 -show_entries stream=sample_rate -of csv=p=0 "$S")
echo "emo src sr=$SR"
ffmpeg -y -loglevel error -i "$S" -af "bass=g=5:f=110,equalizer=f=220:t=q:w=1.2:g=3,equalizer=f=4500:t=q:w=2:g=-2,acompressor=threshold=-20dB:ratio=4:attack=8:release=140:makeup=3,loudnorm=I=-14:TP=-1.5:LRA=9" /root/bradcast/s777_opt/s777_emo_heavyA.wav
ffmpeg -y -loglevel error -i "$S" -af "asetrate=${SR}*0.96,aresample=${SR},atempo=1.041667,bass=g=7:f=105,equalizer=f=200:t=q:w=1.2:g=3,acompressor=threshold=-20dB:ratio=4:attack=8:release=140:makeup=3,loudnorm=I=-14:TP=-1.5:LRA=9" /root/bradcast/s777_opt/s777_emo_heavyB.wav
echo "done:"
ls -1 /root/bradcast/s777_opt/
