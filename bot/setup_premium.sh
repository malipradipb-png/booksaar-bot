#!/bin/bash
# What the premium look needs on top of requirements.txt: the free picture model
set -e
pip install -q torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
pip install -q numpy scipy "opencv-python-headless<5" diffusers==0.32.2 transformers==4.48.3 accelerate==1.3.0 huggingface_hub==0.28.1 peft==0.14.0
