#!/bin/sh
# Export YOLO11s to a fixed 480x640 ONNX graph: models/yolo11s_480x640.onnx.
#
# Ultralytics publishes yolo11s only as a PyTorch checkpoint (no ONNX in the v8.3.0 release), so it is exported once
# in a throwaway venv; the vision venv never gets torch. Needs uv. About 1 GB of downloads, a few minutes.
# Checked on 2026-11-18: yolo11s.pt 19,313,732 bytes, sha256 85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5.
set -eu
HERE=$(cd "$(dirname "$0")/.." && pwd)
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
mkdir "$WORK/dl"
curl -L --fail --retry 4 -o "$WORK/dl/yolo11s.pt" \
  https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11s.pt
echo "85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5  $WORK/dl/yolo11s.pt" | shasum -a 256 -c -
uv venv -q -p 3.12 "$WORK/.venv"
uv pip install -q -p "$WORK/.venv/bin/python" "ultralytics==8.3.*" onnx onnxslim
cd "$WORK" && YOLO_OFFLINE=1 "$WORK/.venv/bin/python" -I -c "
from ultralytics import YOLO
YOLO('$WORK/dl/yolo11s.pt').export(format='onnx', imgsz=(480, 640), dynamic=False, simplify=True, opset=17)"
cp "$WORK/dl/yolo11s.onnx" "$HERE/models/yolo11s_480x640.onnx"
echo "wrote $HERE/models/yolo11s_480x640.onnx"
