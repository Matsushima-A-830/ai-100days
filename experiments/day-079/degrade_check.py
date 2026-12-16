"""day-079 ローカル追加検証: 合成画像に劣化(傾き・ぼかし・ノイズ・JPEG圧縮)を加えてOpenOCRv2の頑健性を見る。
実写真ではない(実写真の代替としての擬似劣化)。
usage: python degrade_check.py <test_images_dir> <out_dir>
"""
import io
import sys
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageFilter
from transformers import AutoModel

REPO = "Yesianrohn/OpenOCRv2"
REVISION = "e315659c76f611c02b1062e11cc95d4d71aab605"
src_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
out_dir.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(0)


def rotate(im):  # 斜め撮影の代替(5度回転)
    return im.rotate(5, expand=True, fillcolor="white", resample=Image.BICUBIC)


def blur(im):  # 手ブレ・ピンボケの代替
    return im.filter(ImageFilter.GaussianBlur(1.5))


def noise(im):  # 暗所ノイズの代替(背景を灰色寄りにしてガウスノイズ σ=25)
    a = np.asarray(im).astype(np.float32) * 0.8 + 30
    a += rng.normal(0, 25, a.shape)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def jpeg(im):  # 低画質JPEG(品質15、0.6倍に縮小してから元サイズに戻す)
    w, h = im.size
    small = im.resize((int(w * 0.6), int(h * 0.6)), Image.BILINEAR)
    buf = io.BytesIO()
    small.save(buf, "JPEG", quality=15)
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGB").resize((w, h), Image.BILINEAR)


def combo(im):  # 全部入り
    return jpeg(noise(blur(rotate(im))))


DEGRADES = {"rotate5": rotate, "blur1.5": blur, "noise25": noise, "jpeg15": jpeg, "combo": combo}

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"device = {device}")
det = AutoModel.from_pretrained(REPO, subfolder="det", revision=REVISION, trust_remote_code=True).to(device).eval()
recs = {n: AutoModel.from_pretrained(REPO, subfolder=s, revision=REVISION, trust_remote_code=True).to(device).eval()
        for n, s in [("ctc", "rec_ctc"), ("ar", "rec_ar")]}

for img_path in sorted(src_dir.glob("*.png")):
    base = Image.open(img_path).convert("RGB")
    for dname, fn in DEGRADES.items():
        im = fn(base)
        im.save(out_dir / f"{img_path.stem}__{dname}.png")
        arr = np.asarray(im)
        for rname, rec in recs.items():
            t0 = time.time()
            res = det.ocr(arr, rec, reading_order="layout")
            print(f"### {img_path.stem} | {dname} | {rname} | {time.time() - t0:.3f}s")
            for r in res["regions"]:
                print(f'{r["rec_score"]:.3f}', repr(r["text"]))
