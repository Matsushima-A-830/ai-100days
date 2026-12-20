---
title: "16GBのゲーミングGPUで21BのMoEを動かすFreeTokenを、RTX 5060 Tiで実際に試した"
emoji: "🧩"
type: "tech"
topics: ["ai", "llm", "moe", "gpu", "oss"]
published: false
---

## これは何か

[FreeToken](https://github.com/FlashML-org/FreeToken)(FlashML-org、Apache-2.0)は、消費者向けGPUでフロンティア級のMoE(Mixture-of-Experts)モデルを動かすことを狙ったエッジネイティブ推論エンジンである。
READMEは「290B+のフロンティアMoEを、手元のゲーミングPCで対話的な速度で動かす」と謳い、GPU・CPU・ホストメモリを一つの弾力的な推論基盤として扱うと説明している。
GitHub Trendingで+73star/日と伸びていたので、筆者の手元のPC(RTX 5060 Ti、VRAM 16GB)で実際に動かしてみた。

- 出典: https://github.com/FlashML-org/FreeToken
- ライセンス: MIT ではなく Apache License 2.0(`LICENSE`で確認)
- 論文: https://arxiv.org/abs/2608.16157

## 看板の290Bは載らないので、動かせる最大規模で試す

まず正直に書くと、看板の「290B級」は筆者のPCでは動かせない。
290B級のMoEは4bit量子化でも重みだけで100GBを超え、本機のホストRAM 30.89 GiBに到底載らないからだ。
そこで、FreeTokenのdocsがknown-goodに挙げるモデルの中から、手元で動かせる最大規模である `openai/gpt-oss-20b`(MXFP4、総約21B・アクティブ約3.6BのMoE)を選んだ。
狙いは「290Bが動くか」ではなく、FreeTokenの肝である **offload機構**——全エキスパートをGPUに載せず、ホストRAMに置いてGPUにはLRUキャッシュだけ持たせ、ミス時にPCIe経由で流し込む仕組み——が16GBのGPUで本当に機能するかを確かめることである。

## インストールで二度つまずいた

FreeTokenのdocsは `uv pip install "freetoken[accel]"` を勧めている。
だがこれは解決に失敗した。
freetokenが固定依存する `apache-tvm-ffi==0.1.13.post3` がPyPIでyank(取り下げ)済みで、uvは既定でyankされたバージョンを拒否するためだ。
pipはexact-pin(`==`)で指定されたyankは許容するので、`pip install` に切り替えて解決した。

もう一つは `[accel]` が要求する `flashinfer-cubin`(GitHub releasesの約1.5GBのアセット)で、転送が途中で切れることが何度かあった。
resume付きダウンロードだとサイズは合うのにzipとして壊れたファイルが残ったため、毎回ゼロから取得してzip検証が通るまで再試行する方式にした。
回線が安定していれば約60MB/sで一気に落ちた。

## RTX 50系では、素のままだと起動すらしない

インストール後、`ft serve --model gpt-oss-20b` で起動すると、途中でエンジンが落ちた。

```
Failed to get device capability: SM 12.x requires CUDA >= 12.9.
RuntimeError: FlashInfer requires GPUs with sm75 or higher
Backend worker is gone and cannot be restarted; stopping the API server
```

RTX 5060 Tiはsm_120(Blackwell)で、sm75以上という条件を当然満たしている。
原因はflashinferがこのGPUのアーキテクチャを自動検出できず、対象アーキのリストが空になったまま `check_cuda_arch()` が誤って例外を投げていたことだった。
環境変数 `FLASHINFER_CUDA_ARCH_LIST="12.0a"` を与えてアーキを明示すると、チェックを通過し、RoPEカーネルはプリビルドの `flashinfer-jit-cache` から読み込まれて(その場での再コンパイルは不要)正常に起動した。
FreeTokenは「RTX 30/40/50シリーズをネイティブサポート」と明記しているが、`install.sh` もdocsもこの環境変数を設定していないため、RTX 50系で素のpip導入をすると最初にここで止まる。

## 起動すると、offloadが自動で選ばれ16GBをほぼ使い切る

起動ログを見ると、MoE戦略は指定しなくても `offload` が自動選択されていた。

```
Resolved config: moe_strategy='offload', attention_backend='triton', cache_type='swa_radix'
Free memory before loading model: 14.79 GiB
Allocating 11692 tokens for KV cache, K + V = 0.36 GiB
Free memory after initialization: 0.00 GiB
API server is ready to serve on 127.0.0.1:1919
```

16GBのVRAMに21BのMoEの全エキスパートは載らないので、エキスパートはホストRAMへ逃がし、GPUにはキャッシュとKVだけを置く構成になった。
稼働中はVRAMを15.9GB使い切り、ホストRAMも約16GB使っていた。
重みロードからready まではエキスパートバンク構築・CUDAグラフ捕捉・warmupを含めて約32秒だった。

OpenAI互換APIに投げると、ちゃんと答えが返る。

```
$ curl -s http://127.0.0.1:1919/v1/chat/completions -d '{"model":"gpt-oss-20b",
    "messages":[{"role":"user","content":"In one sentence, what is a Mixture-of-Experts model?"}]}'
→ "A Mixture-of-Experts model is a machine-learning architecture that blends the outputs of
   several specialized sub-models (experts) according to weights produced by a gating network ..."
```

## 速度を実測する

FreeToken同梱の `ft bench serve` で測った。
randomなプロンプトはMoEのエキスパート選択が実テキストと異なり、offloadの速度が代表的でないとツール自身が警告するので、代表値は実プロンプトの `gsm8k` で採った。

| 条件 | 1リクエストのdecode (tok/s) | 集約スループット (tok/s) | TTFT中央値 (ms) |
|---|---|---|---|
| bs=1(対話) | 42.1 | 39.4 | 582 |
| bs=4(同時4本) | 19.4 | 59.3 | 1125 |

対話(bs=1)では約42 tok/sで、16GBのGPUに収まらない21BのMoEを体感的に十分な速度で回せた。
一方、同時に4本投げると集約では59 tok/sまで伸びるが、1リクエストあたりは約18 tok/sに落ちる。
バッチを増やすほど1ステップで必要なエキスパートの種類が増え、PCIe経由のエキスパート転送が律速になる——offload方式の素直なトレードオフが、そのまま数字に出た。

## 学び・気づき

「290BをゲーミングPCで」という看板は本機のRAMでは検証範囲外だったが、その手前の「16GBのGPUに載り切らないMoEを、エキスパートをRAMに逃がして動かす」という中核の仕掛けは、21Bのモデルで確かに機能していた。
派手なモデルサイズの数字よりも、起動時に戦略を自動で `offload` に切り替え、VRAMをエキスパートキャッシュとKVに弾力的に割り当てる地道な部分に、このエンジンの実力が出ていると感じた。
同時に、advertise通り「RTX 50系ネイティブ対応」のはずが素のインストールでは起動しない、依存にyank済みパッケージが残っているといった粗さもあり、話題のツールを自分のハードウェアで動かして初めて見えるものは多い。

出典: https://github.com/FlashML-org/FreeToken (Apache License 2.0)
