"""Screen-sensitivity proof-of-concept (inference only, no training/RL).

For 6 CUASense (screen, element) rows, ask a small open-weight VLM
(HuggingFaceTB/SmolVLM-256M-Instruct, Apache-2.0, CPU inference) the same
question twice: once with the original current screenshot, once with the
swapped (counterfactual) screenshot from the same row. If the model answers
near-identically regardless of which screenshot it saw, that reproduces the
"decided without looking at the screen" failure mode GPL targets. This does
NOT run GPL's own policies (Qwen3.5-9B / UI-Venus-2-9B) or any RL training;
see results.md for why, and for how this simplification differs from the
paper's actual CUASense protocol.
"""
import json
import time

import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

MODEL_ID = "HuggingFaceTB/SmolVLM-256M-Instruct"
DATA_ROOT = "data/CUASense"
PICKED = "samples/picked.jsonl"
OUT = "samples/poc_results.jsonl"

PROMPT = (
    "Task: {instruction}\n"
    "The current screenshot is shown. In one short sentence, name the single "
    "UI element (button, icon, menu item, or field) the user should click or "
    "type into next, and where on the screen it is."
)


def ask(model, processor, image_path, instruction):
    img = Image.open(f"{DATA_ROOT}/{image_path}").convert("RGB")
    messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": PROMPT.format(instruction=instruction)}]}]
    chat_prompt = processor.apply_chat_template(messages, add_generation_prompt=True)
    inputs = processor(text=chat_prompt, images=[img], return_tensors="pt")
    out = model.generate(**inputs, max_new_tokens=60, do_sample=False)
    text = processor.batch_decode(out, skip_special_tokens=True)[0]
    return text.split("Assistant:", 1)[-1].strip()


def main():
    processor = AutoProcessor.from_pretrained(MODEL_ID)
    model = AutoModelForImageTextToText.from_pretrained(MODEL_ID, dtype=torch.float32)
    rows = [json.loads(line) for line in open(PICKED, encoding="utf-8")]

    with open(OUT, "w", encoding="utf-8") as f:
        for row in rows:
            t0 = time.time()
            ans_original = ask(model, processor, row["image_original"], row["instruction"])
            ans_swapped = ask(model, processor, row["image_swapped"], row["instruction"])
            same = ans_original.strip().casefold() == ans_swapped.strip().casefold()
            record = {
                "id": row["id"],
                "level": row["level"],
                "edited_area_bin": row["edited_area_bin"],
                "instruction": row["instruction"],
                "answer_original": ans_original,
                "answer_swapped": ans_swapped,
                "identical_text": same,
                "seconds": round(time.time() - t0, 1),
            }
            print(json.dumps(record, ensure_ascii=False))
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
