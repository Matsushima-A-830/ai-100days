from huggingface_hub import hf_hub_download
import sys
repo = "unsloth/Qwen4-35B-A3B-GGUF"
files = [
    "UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf",
    "UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00002-of-00002.gguf",
]
for f in files:
    print("downloading", f, flush=True)
    path = hf_hub_download(repo_id=repo, filename=f, local_dir="model")
    print("done", path, flush=True)
