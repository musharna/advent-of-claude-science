#!/bin/bash
# Renders all 753 frames (NVIDIA GPU, about 30 minutes); finished frames are kept on a restart.
set -e -o pipefail
cd "$(dirname "$0")"
r() { "${BLENDER:-blender}" -b -P scene.py -- --spp 64 "$@" | grep --line-buffered -E "FRAME_OK|Error:|no CUDA"; }
r --out frames/color
r --out frames/marked --style marked
r --out frames/quad --style marked --quad
