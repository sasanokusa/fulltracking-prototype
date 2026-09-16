# このPCでBlender MCPを使う

通常は `/Applications/Blender 5.2.app` を開き、Blender MCPのサーバーを開始して、Codexに登録した `blender` を使います。ローカル接続だけを使用します。

現在のタスクに新規MCPツールがまだ読み込まれていない場合、同梱のクライアントから同じMCPサーバーを呼べます。PythonとBlenderのパスはこのPC用です。

```sh
cd /Users/ryoike/Documents/fulltracking_prototype/hardware/tracker_case
/Users/ryoike/.local/share/blender-mcp/venv/bin/python blender_mcp_client.py tool get_addon_status
/Users/ryoike/.local/share/blender-mcp/venv/bin/python blender_mcp_client.py code build_case.py
```

ビルドは現在のシーンを作り直すため、別の作業ファイルを開いた状態では実行しないでください。モデルを開くだけなら `design/tracker_case_compact_r2.blend` を使います。

## 画面を使わない一時実行

Blenderの標準アドオンはUIタイマーを使用します。同梱の背景実行アダプターは、別のBlenderプロセスで同じキューをメインスレッドから処理します。アドオンのインストール済みファイルは変更しません。

```sh
cd /Users/ryoike/Documents/fulltracking_prototype/hardware/tracker_case
rm -f validation/stop_background
DISABLE_TELEMETRY=true '/Applications/Blender 5.2.app/Contents/MacOS/Blender' --background --factory-startup --python blender_mcp_background.py
```

別のターミナルから順に実行します。一度に一つのクライアントを使用してください。

```sh
BLENDER_PORT=9877 /Users/ryoike/.local/share/blender-mcp/venv/bin/python blender_mcp_client.py code build_case.py
BLENDER_PORT=9877 /Users/ryoike/.local/share/blender-mcp/venv/bin/python blender_mcp_client.py code export_validation.py
/Users/ryoike/.local/share/blender-mcp/venv/bin/python validate_case.py
BLENDER_PORT=9877 /Users/ryoike/.local/share/blender-mcp/venv/bin/python blender_mcp_client.py code render_case.py
```

終了するときは `touch validation/stop_background`。背景実行ではビューポートのスクリーンショットは使わず、レンダリングしたPNGを確認します。

独立検査には同じvenvへ導入したtrimesh、manifold3d、networkxを使用しています。CodexのMCP登録は通常のGUI用ポート9876を維持しています。
