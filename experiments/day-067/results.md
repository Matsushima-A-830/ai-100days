# Day 067 検証結果: autoclip (zhouxiaoka/autoclip) の「ゼロAPIキー」モード

- 対象: https://github.com/zhouxiaoka/autoclip (MIT license, `autoclip-mcp` 1.6.5 を PyPI からインストール)
- 検証環境: Routineのクラウドサンドボックス (Python 3.11.18, ffmpeg 6.1.1 プリインストール)
- 検証日: 2026-12-04

## 要約

today.mdで想定していた「ローカルLLM(Ollama)でハイライトを自動判定する」経路は、
このRoutine実行環境のネットワーク制約で**そもそもセットアップできなかった**(後述)。
代わりに、autoclip自身がREADME/SKILL.mdで明記している**「ゼロAPIキーモード」**
(コーディングエージェント自身が字幕を読んでハイライトを計画し、LLM呼び出しなしで
ツールに描画だけさせる経路)に切り替えて検証した。これは「このチャレンジでAIエージェント
(筆者own Claude Code)が動画編集ツールをMCP/CLI越しに操作する」という当初の記事の
切り口によりストレートに合致する。

結果: `autoclip ingest` → (筆者=エージェントが字幕を読んでクリップ計画を作成) →
`autoclip render` という2ステップのみで、実際に縦型(1080x1920)のショート動画2本
(各2プラットフォーム向け、計4ファイル)・字幕焼き込み・カバー画像・投稿文案つきの
publish-kit ZIPが生成された。両ステップとも `"llm_calls": 0` が返り、課金APIは
一切呼ばれていない。

## 1. 環境準備とネットワーク制約(Routine環境固有、記事には書かない)

```
$ which ffmpeg python3 uv uvx ollama node npm
/usr/bin/ffmpeg
/usr/local/bin/python3
/root/.local/bin/uv
/root/.local/bin/uvx
(ollama: command not found)
```

Ollamaのバイナリ自体はGitHub Releases経由でダウンロードできる可能性があったが、
モデルの取得先である `ollama.com` と `registry.ollama.ai` はこのRoutine実行環境の
プロキシで403ブロックされていることを確認した。

```
$ curl -sS -m 8 -o /dev/null -w "%{http_code}\n" https://ollama.com
000 (CONNECT tunnel failed, response 403)
$ curl -sS -m 8 -o /dev/null -w "%{http_code}\n" https://registry.ollama.ai
000 (CONNECT tunnel failed, response 403)
```

一方 `huggingface.co` (200) と `pypi.org` (200) は到達可能だった。つまり
「ローカルWhisper/FunASRのモデルをHugging Faceから取得する」ことはできても、
「Ollamaでローカルモデルを動かしてAIにハイライト判定をさせる」経路はこの
Routine環境では検証できない。これは**ツール自体の制約ではなくRoutine実行環境の
ネットワーク制約**と判断し(CLAUDE.mdの分類基準に従い)、記事・X投稿案・noteでは
触れない。人間のローカルPCでOllamaを使ったクラウドLLM非依存の通常フロー
(`autoclip run --provider ollama ...`)はローカルPCで検証した(末尾「ローカル検証」節)。

## 2. ゼロAPIキーモードへの切り替え

autoclipのREADME「2. CLI & MCP」セクションとリポジトリ同梱の `skills/autoclip/SKILL.md`
(AIエージェント向け利用ガイド)には、「`AUTOCLIP_API_KEY` 未設定でも、呼び出し元の
エージェント自身(Claude Code / Codex / Cursor等)が字幕を読んでクリップ計画を立て、
`prepare_media`→`render_from_plan`(CLIでは `ingest`→`render`)の2段階でLLM呼び出し
ゼロのまま成果物を描画できる」という「零 API Key 模式」が明記されている。
CLI実装 (`backend/cli.py`) にも `ingest`/`render` サブコマンドとして実在することを
ソースで確認した上でこちらを検証対象にした。

```
$ pip install autoclip-mcp
Successfully installed autoclip-mcp-1.6.5 ...

$ autoclip --version
autoclip 1.6.5

$ autoclip doctor --json
{
  "ffmpeg": {"ok": true, "path": "/usr/bin/ffmpeg", "libass": true},
  "whisper": {"ok": false, "status": "not_installed", ...},
  "llm": {"ok": false, "provider": "dashscope", "available": false,
          "error": "未配置 API Key。..."},
  "visual": {"ok": true, "code": "optional", "label": "未启用"}
}
```

`whisper`/`llm` が未設定なのは意図通り(今回のゼロAPIキー経路ではどちらも使わない)。

## 3. 検証素材(自作)

実在するポッドキャスト/インタビュー動画を使うと著作権・出典明記の問題が生じるため、
today.mdの方針通り**筆者が自分で用意した動画**を使った。具体的には:

1. `material/script.txt` に筆者自身が書いた67秒分のナレーション原稿(英語、AI動画編集
   ツールの感想という体裁)を用意。
2. OSSのTTSエンジン `espeak-ng` (Debianパッケージ、Routine環境にapt-getで追加導入)で
   各行を読み上げ、`ffprobe` で実際の発話時間を測り、その時間に正確に一致するSRT字幕
   (`material/talk.srt`)を自動生成(`material/build_material.py`)。
3. ffmpegの `color` ソース + `drawtext` フィルタで1280x720・67.1秒の背景動画を作り、
   ナレーション音声と合成(`material/talk.mp4`)。

```
$ python3 material/build_material.py
narration duration: 67.15s, segments: 7
wrote material/talk.srt
  [  0.00 -   5.68] Welcome back. Today I want to talk about why I stopped writi...
  ...(7 cues)
```

これは実在のコンテンツではなく**パイプライン検証用の自作テスト素材**であることを
明記する。記事・X投稿案でも「実在するポッドキャストを切り抜いた」ではなく
「自作のテスト動画で検証した」と正直に書く。

## 4. Step 1: `autoclip ingest` (零 LLM 呼び出し)

```
$ autoclip ingest material/talk.mp4 --srt material/talk.srt --name day067-test --no-transcribe
{
  "ok": true,
  "project_id": "b06db477-1192-4719-84f9-253031f8c27e",
  "transcription_engine": "provided",
  "duration_sec": 67.14,
  "width": 1280, "height": 720,
  "cue_count": 7,
  "llm_calls": 0
}
```

既存のSRT(自作)をそのまま使ったので `transcription_engine: "provided"`。
ここで返ってきた `transcript_preview` (7キュー、各開始/終了秒とテキスト)を
筆者(エージェント)が読んで、どの区間をショート動画にするか自分で判断した。

## 5. Step 2: クリップ計画を自分で作成 → `autoclip render`

字幕を読んで、2本のクリップを選定した(`material/plan.json`):

| clip | 区間 | タイトル | hook |
|---|---|---|---|
| clip-local-first | 16.0–36.3s (20.3s) | No subscription, no API key | I stopped paying for cloud editing tools |
| clip-agent-planned | 36.4–58.0s (21.6s) | An AI agent plans the clips itself | The agent read the transcript and planned the cuts |

```
$ autoclip render b06db477-1192-4719-84f9-253031f8c27e --plan material/plan.json
```

1回目は失敗した:

```
{"ok": false, "error_code": "invalid_input", "error": "缺少中文字体，无法烧录开头文字，请安装 Noto Sans CJK"}
```

字幕・タイトルは英語のみ(中国語文字は一切含まない)なのに、CJKフォント
`Noto Sans CJK` が入っていないと起動時フォントチェックで弾かれた。これは
**ツール側の挙動**であり(README/Quick Startの前提は「Python 3.10+ と FFmpeg のみ」
としか書かれておらず、CJKフォント必須とは明記されていない)、検証に直接関係する
失敗として記録する。`apt-get install fonts-noto-cjk` で回避できた。

```
$ apt-get install -y --no-install-recommends fonts-noto-cjk
...
$ autoclip render b06db477-1192-4719-84f9-253031f8c27e --plan material/plan.json
{
  "ok": true,
  "clip_count": 4,
  "llm_calls": 0,
  "outputs": [
    {"clip_id": "clip-local-first", "platform": "youtube_shorts",
     "render": {"duration": 20.3, "width": 1080, "height": 1920, "template": "classic"}},
    {"clip_id": "clip-local-first", "platform": "tiktok", ...},
    {"clip_id": "clip-agent-planned", "platform": "youtube_shorts", ...},
    {"clip_id": "clip-agent-planned", "platform": "tiktok", ...}
  ]
}
```

2クリップ×2プラットフォーム(`youtube_shorts`, `tiktok`)=計4本の縦型動画・
カバー画像・publish-kit ZIPが生成された。`ingest`完了(ログタイムスタンプ
01:10:44)から`render`完了(01:12:04)まで実測**約80秒**、課金APIコール0回。

## 6. 成果物を実際に目視確認した

JSONが`"ok": true`を返しただけでなく、実ファイルを `ffprobe` と フレーム抽出で確認した。

```
$ ffprobe -show_entries stream=codec_type,width,height -show_entries format=duration \
    data/projects/.../zk_clip-local-first_youtube_shorts_423f2f0c.mp4
width=1080
height=1920
duration=20.300000
```

- `material/frames/clipA_frame.jpg`: 本編クリップの1フレーム。hookテキスト
  "I stopped paying for cloud editing tools" のオーバーレイと、画面下部の
  字幕("Then I found a tool that runs entirely on my own")が実際に焼き込まれ、
  9:16へのクロップ(背景の"...-FIRST, NO AP..."が左右で見切れている)も確認できた。
- `material/frames/clipA_cover.jpg`: カバー画像。"ZERO-KEY / VIDEO EDITING" という
  `cover_title` がタイポグラフィとして実際に生成されていた。
- `material/frames/clipB_frame.jpg`: 2本目のクリップのhook
  "The agent read the transcript and planned the cuts" も同様に確認。
- publish-kit ZIP (`clip-local-first-youtube_shorts-....zip`) の中身:

```
$ unzip -l clip-local-first-youtube_shorts-3cad3a733d85.zip
  No subscription, no API key.mp4
  No subscription, no API key cover.jpg
  No subscription, no API key post.txt

$ unzip -p ... "post.txt"
Platform: YouTube Shorts 9:16

No subscription, no API key

#ai #localfirst #opensource
```

動画・カバー・投稿文案(タイトル+ハッシュタグ)がそのままZIPにまとまっており、
「人間が夜に開いてそのまま使える」形になっていた。

## 7. ライセンス・セキュリティ確認

- ライセンス: MIT (`LICENSE`冒頭に `Copyright (c) 2024 AutoClip Team`)。
- backlog.mdには「ある第三方スキャナが`SKILL.md`に"secret-exfiltration"疑いの
  中程度アラートを出している」という情報があったため、該当ファイル
  (`skills/autoclip/SKILL.md`)と、テレメトリ実装
  (`backend/services/mcp_telemetry.py`)を実際に読んで確認した。
  - `SKILL.md`はエージェント向けの利用ガイド(中国語)で、むしろ
    「模型密钥放在桌面应用的设置里...不要把 key 写进工具参数或对话」
    (キーはツール引数や会話に書くな)と明記していた。
  - テレメトリは `tool`, `client`, `duration`, `ok`, `error_code` のみを送信し、
    コード冒頭のdocstringにも「Paths, secrets and free text are not properties.」
    と明記されている。opt-outも可能な実装だった。
  - 今回読んだ範囲では、シークレットを外部送信するコードは見つからなかった。
    ただし全量の静的/動的セキュリティ監査は1日の検証範囲外のため実施しておらず、
    「アラートは誤検知だった」と断定はできない。読者が自分の環境で使う際は
    念のため最新版のSKILL.md・MCPサーバーコードを確認することを勧める。

## 8. 日本語記事の有無

today.md/backlog.md記載の通り、2026-12-03分リサーチ(PR #228)でZenn/Qiita/note
いずれも0件を確認済み。

## 9. 未検証のまま持ち越す点

- OllamaローカルLLMによる経路はローカルPCで検証した(次節)。
- デスクトップGUI自体の動作確認はヘッドレス環境のため未実施(Routine環境の制約、
  記事には書かない)。

## ローカル検証(人間のPC、2026-12-04)

環境: WSL2 Ubuntu 24.04 / Python 3.14.7 / ffmpeg 6.1.1 / ollama 0.35.1 / GeForce RTX 5060 Ti 16GB。
`autoclip-mcp==1.6.5` をvenvに入れ、このPRの `material/` (talk.mp4・talk.srt・plan.json) をそのまま使用。
ログは `local/logs/`(パスは伏せ字に置換)。

### L-1. ゼロAPIキー経路の再現

- `doctor --json`: ffmpeg ok / whisper not_installed / llm 未設定(dashscope)で、Routine環境と同じ。
- `ingest --srt --no-transcribe`: `cue_count: 7`, `duration_sec: 67.14`, `llm_calls: 0`(`local/logs/01-ingest.log`)。
- `render`(fonts-noto-cjk 未導入): `{"ok": false, "error_code": "invalid_input", "error": "缺少中文字体，无法烧录开头文字，请安装 Noto Sans CJK"}`、exit code 2。Routine環境と同じ失敗がローカルでも再現した。
  - 判定は `backend/services/publish_export.py` の `resolve_cjk_font()` で、
    `/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc` など固定パスの存在だけを見ている。
    ユーザーフォルダにフォントを置いても通らず、システムへのインストールが必要。
- `sudo apt-get install -y fonts-noto-cjk` 後の `render`: `ok: true`、4本(1080x1920、20.3s×2 / 21.6s×2)、`llm_calls: 0`。
  render単体の所要は24秒(21:48:22→21:48:46)。
- 生成物を目視確認: hook "I stopped paying for cloud editing tools"、字幕焼き込み、9:16クロップ、
  カバー "ZERO-KEY / VIDEO EDITING"、publish-kitの post.txt(タイトル+`#ai #localfirst #opensource`)
  (`local/clipA_frame_and_cover_local.jpg`)。

### L-2. Ollamaローカルモデルによるハイライト自動判定

README記載の `--llm-provider ollama --llm-model ...` は `autoclip: error: unrecognized arguments` で止まった。
正しいフラグは `--provider` / `--model`(README.md修正済み)。

| モデル | elapsed_sec | clips | collections |
|---|---|---|---|
| qwen2.5:7b-instruct | 37.3 | 3 | 1 |
| qwen2.5:14b-instruct | 115.4 | 3 | 0 |

7B(`local/logs/03-run-ollama-7b.log`):

| 区間 | score | タイトル |
|---|---|---|
| 00:36.519–01:06.795 | 0.92 | 一分钟生成带字幕短视频：本地工具如何改变效率游戏 |
| 00:16.133–00:36.169 | 0.87 | 发现一个超实用的本地工具，完全离线无需订阅 |
| 00:00.000–00:15.783 | 0.75 | 分享个人经验揭示今日话题：让你意想不到的直播内容揭晓 |

合集: 「直播互动」(clip 1, 3)。

14B(`local/logs/04-run-ollama-14b.log`):

| 区間 | score | タイトル |
|---|---|---|
| 00:16.133–00:36.169 | 0.82 | 无需云服务，这款本地运行工具给你带来全新惊喜 |
| 00:48.917–01:06.795 | 0.78 | 实验验证：本地化工具的高效与前景 |
| 00:36.519–00:48.567 | 0.75 | 本地编码代理：高效字幕选择与渲染的秘密武器 |

観察:
- どちらもクラウドAPIキー無しで完走した。7B・14Bとも16.1〜36.2秒の区間を選んでおり、これはエージェントが計画した clip-local-first(16.0–36.3s)とほぼ同じ区間。
- 出力クリップは元動画と同じ1280x720(ffprobeで確認)。縦型化・hook・カバー・publish-kitは `run` では作られない。
- 素材は英語だがタイトル・理由・合集名はすべて中国語で生成された。
- 7Bは配信(直播)ではない素材に「直播互动」「直播内容」という言葉を使った。14Bにはこの取り違えは無かった。
