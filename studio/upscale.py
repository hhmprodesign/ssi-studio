"""AI-upscale a photo 4x (EDSR, free, offline, ~4-5 min per 1024px photo on CPU) so it can fill a vertical frame.
Usage: python studio/upscale.py in.png out_x4.jpg [in2.png out2_x4.jpg ...]
Needs: pip install "opencv-contrib-python-headless<5" (OpenCV 5 cannot read this model)."""
import os, sys, urllib.request
import cv2

MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache", "EDSR_x4.pb")
if not os.path.exists(MODEL):
    os.makedirs(os.path.dirname(MODEL), exist_ok=True)
    urllib.request.urlretrieve("https://raw.githubusercontent.com/Saafke/EDSR_Tensorflow/master/models/EDSR_x4.pb", MODEL)
sr = cv2.dnn_superres.DnnSuperResImpl_create()
sr.readModel(MODEL); sr.setModel("edsr", 4)
for src, dst in zip(sys.argv[1::2], sys.argv[2::2]):
    cv2.imwrite(dst, sr.upsample(cv2.imread(src)), [cv2.IMWRITE_JPEG_QUALITY, 95])
    print("saved", dst, flush=True)
