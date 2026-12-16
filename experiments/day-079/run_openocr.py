"""OpenOCRv2 (Yesianrohn/OpenOCRv2) をCPUでロードし、テスト画像に対してCTC/ARの両方で推論する。
day-079の検証用スクリプト。結果はstdoutにそのまま出す(results.mdに手で転記する)。
"""
import sys
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from transformers import AutoModel

REPO = "Yesianrohn/OpenOCRv2"
# trust_remote_code で取得するモデルコードを固定する(ローカル検証で使ったリビジョン)
REVISION = "e315659c76f611c02b1062e11cc95d4d71aab605"
IMG_DIR = Path(__file__).parent / "test_images"

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"device = {device}")

t0 = time.time()
det = AutoModel.from_pretrained(REPO, subfolder="det", revision=REVISION, trust_remote_code=True).to(device).eval()
print(f"detector loaded in {time.time() - t0:.1f}s")

recognizers = {}
for name, subfolder in [("ctc", "rec_ctc"), ("ar", "rec_ar")]:
    t0 = time.time()
    recognizers[name] = AutoModel.from_pretrained(REPO, subfolder=subfolder, revision=REVISION, trust_remote_code=True).to(device).eval()
    print(f"{name} recognizer loaded in {time.time() - t0:.1f}s")

images = sorted(IMG_DIR.glob("*.png"))
if len(sys.argv) > 1:
    images = [IMG_DIR / sys.argv[1]]

for img_path in images:
    with Image.open(img_path) as source:
        image = np.asarray(source.convert("RGB"))

    print(f"\n===== {img_path.name} =====")
    for name, rec in recognizers.items():
        t0 = time.time()
        result = det.ocr(image, rec, reading_order="layout")
        elapsed = time.time() - t0
        print(f"--- {name} ({elapsed:.3f}s) ---")
        print("\n".join(result["text"]))
        for region in result["regions"]:
            print(f'{region["rec_score"]:.3f}', repr(region["text"]))
