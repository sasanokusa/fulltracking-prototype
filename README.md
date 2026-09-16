# Full Tracking Prototype

XIAO nRF52840・LSM6DSR・バッテリーを使うトラッカーの試作データです。中継基板、3Dプリント用ケース、設計スクリプト、検証結果、説明画像と配布ZIPをまとめています。

## 現在使うデータ

| 用途 | データ | 印刷対象 |
|---|---|---|
| 通常のケース | [V4.3 MAIN](hardware/tracker_case_v4_3_main/README.md) | 支柱を削除した蓋。既存のV4本体・仕切り板を使用。 |
| 円形部の精度対策を試す派生案 | [V4.3F FORK](hardware/tracker_case_v4_3_fork_roundness/README.md) | 八角形の穴・位置決めを持つ専用本体と蓋。FORK同士をセットで使用。 |
| 本体・仕切り板 | [ケースV4](hardware/tracker_case_v4/README.md) | MAINで使用する本体・仕切り板。 |
| 中継基板 | [Tracker Bridge R2](hardware/tracker_bridge_r2/README.md) | KiCad設計、Gerber、基板の3Dプリント用ダミー。 |

MAINとFORKは別の設計フォルダです。FORKの円形部対策はMAINのモデルへ適用していません。[最新版の案内](hardware/CURRENT_CASE.md)と[バリエーション一覧](hardware/tracker_case_variants.json)を参照してください。

### 印刷用パッケージ

- [V4.3 MAIN一式](hardware/tracker_case_v4_3_MAIN_PRINT.zip)
- [V4.3F FORK一式・テスト片](hardware/tracker_case_v4_3_FORK_ROUNDNESS_PRINT.zip)
- [元のV4印刷パッケージ](hardware/tracker_case_v4_print.zip)

STLはmm単位・100%倍率、印刷方向に配置済みです。各版のREADMEで必要部品と組立方法を確認してください。CAD上の干渉・メッシュ・積層断面の確認結果を含みますが、実機の耐久や材料強度を保証するものではありません。

## フォルダ構成

- `hardware/tracker_bridge*`：基板設計・製造用データ・基板ダミー。
- `hardware/tracker_case*`：ケースの各版、Blenderデータ、STL、生成・検証スクリプト、画像。
- `hardware/fit_revision_2026-09-14`：実測後の嵌合修正版とテスト片。
- `sites/tracker-v4-gallery`：V4の画像付き説明サイトのソースと静的ページ。
- `tmp/tracker_case_r1_intermediate`：初期設計の中間データ。
- `tmp/pdfs`：配線PDFから作成した参照画像・テキスト。
- ルートの配線PDF・`仕様定義.md`：元資料。

旧版は比較・再現用に保存しています。新規印刷では「現在使うデータ」から選んでください。V4説明サイトの画像はV4時点のもので、V4.3 MAIN/FORKの説明はそれぞれのREADMEが最新です。

## Gitで管理する範囲

設計ソースに加え、STL・Blender・Gerber・画像・配布ZIP・検証レポートも通常のGitで保存しています。Git LFSは不要です。ツールのダウンロードキャッシュ、認証情報、実行ログ、自動バックアップ、ローカルのGit管理情報は除外します。

既存のSites用Git管理はローカルで維持し、その通常ファイルをこのリポジトリにも保存しています。GitHubからcloneした際は、説明サイトも通常のフォルダとして取得できます。サイト公開の設定を変更する作業ではありません。

Blender/KiCadのバージョンや操作方法は各フォルダのREADMEを参照してください。一部スクリプトの実行例・実行パス・過去の検証記録には、作成時のmacOS環境の絶対パスが含まれます。別環境で再生成するときは実行パスを合わせてください。
