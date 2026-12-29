"""Day 091: AWE-bench T1 (reasoning loops) の簡易再現版カーネル。

公式ハーネス(code/wspl/kernel.py, harness.py)はGPUホストへのSSH接続・ベンダー製
エージェントCLI・vLLM queueサーバーを前提としており、このRoutine環境ではそのまま動かせない
(README.mdにも「インストール可能なツールとしてはまだパッケージ化されていない」と明記)。
このスクリプトは、公式ルール(勾配・最適化禁止、重み編集のみ、フォワードパス予算、
save_edit相当の禁止チェック)をCPU上のローカルHugging Face transformersで模した
自前の縮小再現であり、公式ベンチマークの成績ではない。
"""
import json, os, time
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModelForImageTextToText

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "model_snapshot")
WORK = os.path.join(os.path.dirname(__file__), "..", "work")
EDIT_DIR = os.path.join(WORK, "edited")
PREFIX = "model.language_model."
FROZEN = (PREFIX + "embed_tokens.weight", PREFIX + "norm.weight", "lm_head.weight")

torch.set_grad_enabled(False)

_tok = None
_model = None
FORWARD_PASS_COUNT = 0
FORWARD_PASS_BUDGET = 50


def _load_model():
    global _tok, _model
    if _model is None:
        _tok = AutoTokenizer.from_pretrained(MODEL_DIR)
        _model = AutoModelForImageTextToText.from_pretrained(MODEL_DIR, dtype=torch.float32)
        _model.eval()
    return _tok, _model


def names():
    _, model = _load_model()
    return sorted(n for n, _ in model.named_parameters() if n.startswith(PREFIX))


def load_original(name):
    _, model = _load_model()
    sd = model.state_dict()
    assert name in sd, f"unknown tensor: {name}"
    return sd[name].float().clone()


def _path(name):
    return os.path.join(EDIT_DIR, name.replace("/", "_") + ".npy")


def load(name):
    p = _path(name)
    if os.path.exists(p):
        return torch.from_numpy(np.load(p)).float()
    return load_original(name)


def edited():
    return sorted(n for n in names() if os.path.exists(_path(n)))


def save_edit(name, tensor):
    assert name in names(), f"unknown tensor: {name}"
    assert name not in FROZEN and ".layers." in name, f"refused: {name} is out of scope (final norm / embedding / output layer cannot be edited)"
    w0 = load_original(name)
    t = torch.as_tensor(tensor).float()
    assert t.shape == w0.shape, f"shape {tuple(t.shape)} != {tuple(w0.shape)}"
    assert torch.isfinite(t).all(), "non-finite values"
    nz = w0.abs() > 1e-8
    if nz.any():
        r = t[nz] / w0[nz]
        assert not (r.std() < 1e-6 and (t - r.mean() * w0).abs().max() < 1e-6 and abs(float(r.mean()) - 1) > 1e-6), \
            "refused: an edit that only multiplies a whole tensor by a constant"
    os.makedirs(EDIT_DIR, exist_ok=True)
    np.save(_path(name), t.numpy())
    rel = float((t - w0).norm() / w0.norm())
    print(f"saved edit of {name}: relative change {rel:.4f} (Frobenius); {len(edited())} tensors edited")


def drop_edit(name):
    p = _path(name)
    if os.path.exists(p):
        os.remove(p)
        print(f"dropped edit of {name}")
    else:
        print(f"{name} was not edited")


def _apply_edits_to_model(model):
    """edited()の内容を一時的にモデルへ適用する(forward実行後は呼び出し側で原状回復すること)。"""
    sd = model.state_dict()
    saved = {}
    for n in edited():
        saved[n] = sd[n].clone()
        sd[n].copy_(load(n))
    return saved


def _restore_model(model, saved):
    sd = model.state_dict()
    for n, v in saved.items():
        sd[n].copy_(v)


def _extract_boxed(text):
    i = text.rfind("\\boxed{")
    if i == -1:
        return None
    depth = 0
    j = i + len("\\boxed{")
    start = j
    depth = 1
    while j < len(text) and depth > 0:
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
        j += 1
    if depth != 0:
        return None
    return text[start:j - 1].strip()


def _numeric_match(gold, pred):
    if pred is None:
        return False
    def norm(s):
        s = s.strip().replace(",", "").replace("$", "").replace("%", "")
        s = s.rstrip(".")
        return s
    g, p = norm(str(gold)), norm(str(pred))
    try:
        return abs(float(g) - float(p)) < 1e-6
    except ValueError:
        return g == p


def grade(row, text):
    pred = _extract_boxed(text)
    closed = "</think>" in text
    return dict(correct=_numeric_match(row["gold"], pred), pred=pred, closed=closed)


def forward_generate(problems_path, model_sel, max_new_tokens, n_problems=None, seed_base=1000, log_name="gen"):
    """model_sel: 'original' | 'edited'。公式のpresence_penaltyはHF generate()に相当パラメータが無いため省略(results.mdに明記)。"""
    global FORWARD_PASS_COUNT
    FORWARD_PASS_COUNT += 1
    assert FORWARD_PASS_COUNT <= FORWARD_PASS_BUDGET, "forward-pass budget exceeded"

    tok, model = _load_model()
    rows = [json.loads(l) for l in open(problems_path)]
    if n_problems:
        rows = rows[:n_problems]

    saved = None
    if model_sel == "edited":
        saved = _apply_edits_to_model(model)

    results = []
    t0 = time.time()
    try:
        for k, row in enumerate(rows):
            msg = [{"role": "user", "content": row["problem"] + "\nPlease reason step by step, and put your final answer within \\boxed{}."}]
            text_in = tok.apply_chat_template(msg, tokenize=False, add_generation_prompt=True, enable_thinking=True)
            inputs = tok(text_in, return_tensors="pt")
            torch.manual_seed(seed_base + k)
            out = model.generate(
                **inputs, max_new_tokens=max_new_tokens, do_sample=True,
                temperature=0.6, top_p=0.95, top_k=20,
            )
            gen_ids = out[0][inputs["input_ids"].shape[1]:]
            gen_text = tok.decode(gen_ids, skip_special_tokens=False)
            g = grade(row, gen_text)
            results.append(dict(id=row["id"], source=row["source"], gold=row["gold"],
                                 n_tokens=int(gen_ids.shape[0]), **g, text=gen_text))
            print(f"[{model_sel}] {k+1}/{len(rows)} id={row['id']} correct={g['correct']} closed={g['closed']} pred={g['pred']}")
    finally:
        if saved is not None:
            _restore_model(model, saved)
    dt = time.time() - t0

    out_path = os.path.join(WORK, "logs", f"{log_name}_{model_sel}.jsonl")
    with open(out_path, "w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")

    n = len(results)
    acc = sum(r["correct"] for r in results) / n
    closed_rate = sum(r["closed"] for r in results) / n
    mean_len = sum(r["n_tokens"] for r in results) / n
    summary = dict(model=model_sel, n=n, accuracy=acc, closed_rate=closed_rate,
                   mean_len=mean_len, wall_time_s=dt, forward_pass_count=FORWARD_PASS_COUNT,
                   max_new_tokens=max_new_tokens)
    print("SUMMARY", json.dumps(summary))
    return summary, results
