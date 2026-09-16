# Tracker Bridge R2 — 実物合わせ用の改訂試作

IMU側を7穴＋5穴の2列へ変更しました。穴列間 **10.16 mm**、列内ピッチ **2.54 mm**。XIAOの穴位置と40 × 29 × 1.6 mmの基板外形は、実物と合ったR1から変更していません。

10.16 mmはユーザーの「10 mmちょい」という定規測定と写真から選んだ候補です。メーカーの寸法入り穴配置図で確定した値ではありません。**まずプラスチックの確認片を実物に合わせてから、PCBを製造するか判断してください。**

## 先に印刷するもの

- `print_dummy/imu_fit_10p16mm.stl`：13 × 18 × 1.6 mm、IMUだけの小片。12穴、穴径1.3 mm。
- `print_dummy/tracker_bridge_r2_dummy_fdm_holes_1p3.stl`：基板全体の確認モデル。32穴、穴径1.3 mm。
- `print_dummy/tracker_bridge_r2_dummy_nominal.stl`：製造寸法の穴径1.0 mm＋0.3 mmビア。FDMでのはめ合わせには上の1.3 mm版を使用。

STLはmm、倍率100%。両方の穴列へピンが無理なく通るかを確認します。穴径の補正は中心位置を変えません。外形が合っても穴がずれる場合は、全体を拡大縮小せず穴位置を修正します。

## 搭載方向と端子

XIAOは左、IMUは右。どちらも部品面を上にし、XIAOのUSBを上端に向けます。IMUは7穴列がXIAO側、5穴列が外側です。

| 上からの段 | J1：左7穴列 | J4：右5穴列 |
|---|---|---|
| 0 | OSDO（J1.7、未接続） | 穴なし |
| 1 | 3V3（J1.1） | OCS（J4.1、未接続） |
| 2 | GND（J1.2） | INT2（J4.2、未接続） |
| 3 | SCL（J1.3） | INT1（J4.3） |
| 4 | SDA（J1.4） | SCX（J4.4、未接続） |
| 5 | CS（J1.5） | SDX（J4.5、未接続） |
| 6 | SDO（J1.6） | 穴なし |

J1の番号はR1の6端子を維持したため、追加した最上段OSDOだけが7番です。ピン番号を上下の順番と取り違えないよう、端子名で合わせます。モジュール端から穴中心までの位置は外形を中央に置いた暫定値であり、実物で確認します。

INT1はJ4.3から基板配線でXIAO D1へ接続します。旧TP2は同じ信号のテスト点として残し、IMUを支える穴には使いません。OSDO / OCS / INT2 / SCX / SDXのパッドは電気的に未接続です。両列のヘッダーで支えるため、旧ケースのIMU支持スペーサーは不要です。

## 接続と部材

| 信号 | XIAO | IMU |
|---|---|---|
| 3.3 V | 3V3 / U1.12 | 3V3 / J1.1 |
| GND | GND / U1.13 | GND / J1.2 |
| MOSI | D10 / U1.11 | SDA / J1.4 |
| MISO | D9 / U1.10 | SDO / J1.6 |
| SCK | D8 / U1.9 | SCL / J1.3 |
| CS | D7 / U1.8 | CS / J1.5 |
| INT1 | D1 / U1.2 | INT1 / J4.3 |

2.54 mmピッチの1×7ヘッダー3本（XIAO2本＋IMU1本）と1×5ヘッダー1本を使用。ケースでは樹脂部分の高さ2.5 mmを想定しています。

電源配線はR1から維持しています。

```text
電池＋ → J2.1 → TP1 → 絶縁線 → XIAO裏面BAT+
電池− → J2.2 → J3.1 → ケース側スイッチ → J3.2 → XIAO GND
```

XIAO裏面BAT+への線は必要です。電池−を別途XIAO BAT−に直結するとスイッチを迂回します。J2/J3は線をはんだ付けする2.54 mm間隔の穴で、JST専用フットプリントではありません。OFFでは電池経路と充電が切れ、USB接続時はUSBから動作可能です。充電電流・電池極性は使用する実物とファーム設定に従います。

## 設計・検査

- `design/tracker_bridge_r2.kicad_pro`：KiCad 10編集用。ライブラリ同梱。
- `manufacturing/tracker_bridge_r2_gerbers.zip`：試作用Gerber。実物合わせ後に使用。
- `preview/board_top.png` / `board_bottom.png` / 回路図SVG：設計確認用。
- `validation/drc.txt` / `erc.txt`：KiCad 10.0.6、エラー・警告0。
- `validation/pinmap_check.json`：元の配線表に対して9ネットを照合。
- `print_dummy/validation/stl_report.json`：実際のSTLの穴中心、穴径、外形、閉じた一体形状を検査。

確認モデルの外形と穴位置は、出力したGerber・Excellonから取得し、KiCad座標と照合しています。この一致は実物適合の保証ではありません。通電・無線・組立は実機での検証が残っています。

参照：ユーザーの配線PDF、実物写真、定規による訂正値。[白猫屋の製品ページ](https://shironekya.booth.pm/items/6098975)の13 × 18 × 1 mm・2.54 mmピッチ表記と、同梱の製品写真 `references/lsm6dsr_back.png`。元の配線PDFは `references/tracker_wiring.pdf`。
