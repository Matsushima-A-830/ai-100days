# Day 087: agnes-video-generator を動かしてみる

セルフホスト型AI動画生成アプリ [lcy362/agnes-video-generator](https://github.com/lcy362/agnes-video-generator)(MIT)
について、「ローカルGPU不要・無料で動かせる」という触れ込みを実機で検証した。

詳しい経緯・結果は [results.md](./results.md) を参照。

## 再現手順

```bash
# 1. クローン
git clone --depth 1 https://github.com/lcy362/agnes-video-generator.git
cd agnes-video-generator

# 2. Python依存関係インストール(GPU不要、CPUのみ)
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 3. APIキーなしでサーバーを起動してみる
HOST=127.0.0.1 PORT=8765 .venv/bin/python server.py

# 4. 別ターミナルでヘルスチェック・設定確認
curl -s http://127.0.0.1:8765/api/health
curl -s http://127.0.0.1:8765/api/config

# 5. APIキーなしで動画生成タスクを投げてみる(エラーで要求されるはず)
curl -s -X POST http://127.0.0.1:8765/api/tasks -F "idea=a cat walking in a garden"
```

ステップ5で `https://platform.agnes-ai.com` での無料APIキー取得を促すエラーが返る。
実際に動画を生成するには、このサイトでのアカウント登録とAPIキー発行が必要。
本Routineでは、人間の確認なしに第三者サービスへアカウント登録することを避けたため、
ここから先(実際の動画生成)は未検証。**ローカルで無料APIキーを取得できる人がいれば、
`.env`に`AGNES_API_KEY=取得したキー`を設定してサーバーを再起動し、上記ステップ5と同じ
`curl`コマンドを実行することで、4〜12秒の動画生成を追試できる。**(`docs/public/getting-started.md`
にWeb UI経由の詳しい手順もある。)
