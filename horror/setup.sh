#!/bin/bash
# Tools, fonts and the picture model for the horror films
set -e
sudo apt-get update -qq
sudo apt-get install -y -qq ffmpeg libfribidi0 espeak-ng > /dev/null
pip install -q torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
pip install -q -r horror/requirements.txt
mkdir -p fonts
b=https://raw.githubusercontent.com/google/fonts/main/ofl
for f in mukta/Mukta-ExtraBold vt323/VT323-Regular rozhaone/RozhaOne-Regular khand/Khand-Bold kalam/Kalam-Bold; do
  curl -sfL --retry 5 -o "fonts/$(basename $f).ttf" "$b/$f.ttf"
done
