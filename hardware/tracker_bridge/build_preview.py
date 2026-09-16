"""Local, offline assembly preview and 1:1 drill-position template."""
from pathlib import Path
import json, html

R=Path(__file__).resolve().parent
P=R/'preview'
M=json.loads((R/'design/layout_manifest.json').read_text())

def esc(s):return html.escape(str(s))
outline=' '.join(f'{x},{y}' for x,y in M['outline'])
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="840" viewBox="0 0 1120 840" role="img" aria-label="XIAOとLSM6DSRの組立位置。INT1とBATプラスだけ短い線で接続">',
'<rect width="1120" height="840" fill="#f5f7f4"/>',
'<g font-family="Arial, sans-serif"><text x="56" y="54" font-size="21" font-weight="700" fill="#183b30">部品面を上から見た図</text><text x="56" y="82" font-size="15" fill="#577266">IMUの主な6本を直接接続。青いINT1と赤いBAT+の2本だけジャンパー線。</text></g>',
'<g transform="translate(64 138) scale(18)">',
f'<polygon points="{outline}" fill="#1e6650" stroke="#174a3c" stroke-width=".13"/>',
'<rect x="5" y="17.2" width="11.5" height="4.8" fill="#e6cb75" fill-opacity=".32" stroke="#b8862d" stroke-dasharray=".3 .3" stroke-width=".1"/>',
'<rect x="2.1" y="0" width="17.8" height="21" rx="1" fill="#343b3b" stroke="#d6e3dd" stroke-width=".12"/>',
'<rect x="5.1" y="7.2" width="11.8" height="9" rx=".3" fill="#d5ddd6" stroke="#a5b7ac" stroke-width=".08"/>',
'<rect x="6.5" y="-1.5" width="9" height="6.2" rx=".5" fill="#b7c3c5" stroke="#6b7d7e" stroke-width=".12"/>',
'<rect x="7.4" y="-1" width="7.2" height=".65" rx=".25" fill="#344146"/>',
'<rect x="7.9" y="19.4" width="3.4" height="1.2" fill="#6192be"/>',
'<rect x="23.7" y=".8" width="13" height="18" rx=".25" fill="#28649e" stroke="#bdd6e3" stroke-width=".12"/>',
'<rect x="29.5" y="7.4" width="2.5" height="3" fill="#1c2428" stroke="#c4d2d8" stroke-width=".13"/>']

def txt(t,x,y,size=.65,color='#fff',anchor='middle',bold=False):
 svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}" font-family="Arial,sans-serif">{esc(t)}</text>')
for key,(x,y,net) in M['pads'].items():
 color='#e6c973'
 svg.append(f'<circle cx="{x}" cy="{y}" r=".85" fill="{color}"/><circle cx="{x}" cy="{y}" r=".36" fill="#2b3935"/>')
txt('USB-C',11,3.2,.78,'#183b30',bold=True)
txt('XIAO',11,10,.95,'#233e32',bold=True);txt('nRF52840',11,11.6,.85,'#233e32')
txt('D1',4.85,5.65,.6,anchor='start')
for i,t in enumerate(['5V','GND','3V3','D10','D9','D8','D7']):txt(t,17.25,3.1+i*2.54,.55,anchor='end')
txt('LSM6DSR',30.2,3,.75,bold=True)
for i,t in enumerate(['3V3','GND','SCL','SDA','CS','SDO']):txt(t,26.3,5.1+i*2.54,.55,anchor='start')
txt('INT1',34.35,10.15,.55,anchor='end')
svg.append('<circle cx="35.2" cy="9.96" r=".75" fill="#e6c973"/><circle cx="35.2" cy="9.96" r=".32" fill="#2b3935"/>')
svg.append('<path d="M35.2 9.96 L38 9.96 L38 11.5" fill="none" stroke="#72d6ff" stroke-width=".42"/>')
txt('TP2',38,14,.55)
# The underside battery pad location is not a mounting footprint; dashed lead is illustrative.
svg.append('<path d="M12.5 16.8 Q16 14.5 21.2 15.8 L22.7 18.4 L22.7 23" fill="none" stroke="#ff847f" stroke-width=".38" stroke-dasharray=".65 .4"/>')
txt('BAT+ 裏面から',13.6,17.7,.55,'#ffc5bf')
txt('+',27.3,27,.85);txt('-',29.84,27,.85);txt('J2 電池',28.57,22.5,.6)
txt('SW',35.77,27,.7);txt('J3',35.77,22.5,.6);txt('TP1',22.7,26.5,.6)
svg.append('</g>')
svg.append('''<g font-family="Arial, sans-serif" fill="#284537">
<text x="834" y="171" font-size="16" font-weight="700">① XIAO</text><text x="834" y="199" font-size="14">7ピン × 2列</text><text x="834" y="223" font-size="14">USBは上向き</text>
<text x="834" y="285" font-size="16" font-weight="700">② LSM6DSR</text><text x="834" y="313" font-size="14">3V3からSDOの6穴</text><text x="834" y="337" font-size="14">OSDOは使わない</text>
<text x="834" y="399" font-size="16" font-weight="700">③ 電池とスイッチ</text><text x="834" y="427" font-size="14">J2：電池の＋ / −</text><text x="834" y="451" font-size="14">J3：外付けスイッチ</text>
<text x="834" y="513" font-size="16" font-weight="700">④ 絶縁して固定</text><text x="834" y="541" font-size="14">両モジュールを浮かせる</text><text x="834" y="565" font-size="14">IMUの反対側も支える</text>
<text x="56" y="738" font-size="15" font-weight="700">40 × 29 mm / 板厚 1.6 mm / 手はんだ用</text>
<text x="56" y="770" font-size="14">青線：IMU INT1 → TP2　　赤破線：XIAO裏面 BAT+ → TP1（経路は模式図）</text>
<text x="56" y="797" font-size="13" fill="#6e7c74">部品外形と裏面BAT+・反対側INT1の位置は組立の目安です。実物の端子名を確認して接続してください。</text>
</g></svg>''')
(P/'assembly.svg').write_text(''.join(svg))

fit=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
'<rect width="210" height="297" fill="white"/><g fill="#111" font-family="Arial,sans-serif"><text x="20" y="16" font-size="4">Tracker Bridge R1 - 1:1 fit template</text><text x="20" y="22" font-size="2.8">Print at 100%. Measure the 50 mm reference before checking holes.</text></g>',
'<g transform="translate(25 40)">',f'<polygon points="{outline}" fill="none" stroke="black" stroke-width=".15"/>']
for key,(x,y,net) in M['pads'].items():
 fit.append(f'<circle cx="{x}" cy="{y}" r=".5" fill="none" stroke="black" stroke-width=".1"/>')
fit.append('<path d="M2.1 0 H19.9 V21 H2.1 Z M23.7 .8 H36.7 V18.8 H23.7 Z" fill="none" stroke="#888" stroke-width=".1" stroke-dasharray=".5 .5"/>')
fit.append('</g><path d="M25 90 H75 M25 88 V92 M75 88 V92" stroke="black" stroke-width=".2"/><g font-family="Arial,sans-serif" font-size="3"><text x="40" y="96">50 mm reference</text><text x="25" y="106">XIAO row distance: 15.24 mm; pad pitch: 2.54 mm.</text><text x="25" y="112">IMU row: 3V3 / GND / SCL / SDA / CS / SDO (top to bottom).</text><text x="25" y="118">Module envelopes are nominal. INT1 and BAT+ use wires.</text></g></svg>')
(P/'fit_template.svg').write_text(''.join(fit))

page='''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Tracker Bridge R1 — 設計プレビュー</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eef2ee;color:#1b362d;font-family:-apple-system,BlinkMacSystemFont,"Hiragino Kaku Gothic ProN",sans-serif;font-size:15px;line-height:1.8}main{max-width:1120px;margin:0 auto;padding:36px 24px 70px}header{display:flex;align-items:flex-start;justify-content:space-between;gap:20px}h1{font-size:32px;line-height:1.2;margin:8px 0 12px;letter-spacing:-.5px}h2{font-size:21px;margin:30px 0 12px}p{margin:0 0 12px}.eyebrow{font-size:12px;color:#467b60;font-weight:700;letter-spacing:2px}.tag{font-size:12px;padding:6px 12px;border:1px solid #c4d7c7;border-radius:20px;white-space:nowrap;background:#fff}.muted{color:#62766a}.summary{display:flex;gap:30px;flex-wrap:wrap;border-top:1px solid #cfdbd0;border-bottom:1px solid #cfdbd0;padding:16px 0;margin:20px 0}.summary b{font-size:21px}.summary span{display:block;font-size:12px;color:#62766a}.viewer{border:1px solid #cdd9ce;background:#fff;border-radius:12px;overflow:hidden}.tabs{display:flex;gap:6px;padding:12px;flex-wrap:wrap;background:#fafcf9;border-bottom:1px solid #dce5dc}button{padding:9px 16px;border:0;border-radius:6px;background:transparent;color:#456c56;font:inherit;cursor:pointer}button[aria-selected=true]{background:#244f3b;color:#fff}.view{width:100%;display:block;max-height:740px;object-fit:contain;background:#f5f7f4}.caption{font-size:12px;color:#62766a;padding:10px 18px;border-top:1px solid #e3e9e1}.cols{display:grid;grid-template-columns:1fr 1fr;gap:28px}.note{background:#fff;border-left:3px solid #68896e;padding:16px 20px;margin:22px 0}table{width:100%;border-collapse:collapse;background:#fff;font-size:14px}th,td{text-align:left;padding:11px 12px;border-bottom:1px solid #dce5dc}th{background:#dfe9df}.files{display:flex;flex-wrap:wrap;gap:12px;margin-top:18px}.files a{padding:11px 16px;border:1px solid #b3c8b8;background:#fff;border-radius:8px;text-decoration:none}a{color:#176449}ol{padding-left:22px}li{margin:8px 0}small{font-size:12px}.pass{color:#286640}footer{margin-top:32px;font-size:12px;color:#65796c}@media(max-width:680px){main{padding:24px 14px}header{display:block}.tag{display:inline-block;margin-top:10px}h1{font-size:28px}.cols{grid-template-columns:1fr;gap:0}.summary{gap:22px}button{padding:8px 10px;font-size:13px}th,td{font-size:12px;padding:9px 7px}}
</style><main><header><div><div class="eyebrow">FULL TRACKING / HARDWARE</div><h1>Tracker Bridge R1</h1><p>LSM6DSRとXIAOをつなぐ、シンプルな中継基板。</p></div><span class="tag">試作用 · 実機未検証</span></header>
<div class="summary"><div><b>40 × 29 mm</b><span>2層 / 1.6 mm / 手はんだ</span></div><div><b>約310円 / 枚</b><span>5枚製造時・裸基板＋送料の仮換算</span></div><div><b>ジャンパー2本</b><span>IMU INT1 / XIAO BAT+</span></div></div>
<section class="viewer"><nav class="tabs" aria-label="表示切替"><button aria-selected="true" data-src="assembly.svg" data-cap="部品の向きと接続方法。モジュール外形とジャンパー経路は模式図。">組み立ての向き</button><button aria-selected="false" data-src="board_top.png" data-cap="実際のKiCadデータから出力した裸基板の表面。">裸基板・表</button><button aria-selected="false" data-src="board_bottom.png" data-cap="実際のKiCadデータから出力した裏面。裏返して見た向きです。">裸基板・裏</button><button aria-selected="false" data-src="copper.svg" data-cap="実際の配線層とシルク・外形を重ねた表示。">配線</button><button aria-selected="false" data-src="tracker_bridge_r1.svg" data-cap="編集用のKiCad回路図から出力。画像をクリックすると原寸表示を開きます。">回路図</button></nav><a id="full" href="assembly.svg" target="_blank"><img class="view" id="view" src="assembly.svg" alt="組立プレビュー"></a><div class="caption" id="caption">部品の向きと接続方法。モジュール外形とジャンパー経路は模式図。</div></section>
<div class="note"><b>7本の接続は、元のPDFと同じです。</b><br>IMUの3V3 / GND / SCL / SDA / CS / SDOは6ピンで直接接続。反対側のINT1だけ線でTP2へ。XIAO裏面BAT+も線でTP1へつなぎます。電池と外付けスイッチは、それぞれJ2とJ3へ配線します。</div>
<div class="cols"><section><h2>1枚1,000円以内を狙える構成</h2><table><tr><th>ロット</th><th>製造＋送料</th><th>1枚分</th></tr><tr><td>5枚</td><td>$5.20＋$4.47</td><td>約310円</td></tr><tr><td>10枚</td><td>$6.30＋$4.47</td><td>約172円</td></tr></table><p><small>1ドル160円の仮換算。日本向けOCS NEP。2026-09-12の<a href="https://cart.jlcpcb.com/jp/quote" target="_blank">JLCPCB見積もり</a>で確認。</small></p><p>ヘッダー・線・スイッチに150〜300円/台の予算枠を足すと、5枚ロットで<b>約460〜610円/台</b>。6台なら10枚注文して予備を持つ構成も選べます。</p><small class="muted">XIAO・IMU・電池・工具・部材の追加送料は別。税・決済手数料・製造審査後の増額は未確定です。</small></section>
<section><h2>組み立ての要点</h2><ol><li>USBを上に、両モジュールの部品面を上にして搭載。</li><li>約2.5 mmのヘッダースペーサーで浮かせ、IMUの反対側も絶縁材で支える。</li><li>OSDOとSDO、INT1とINT2を取り違えない。</li><li>電池＋はBAT+へ。3V3や5Vにはつながない。</li><li>まず1台をUSBのみで確認し、その後で電池を接続。</li></ol><small class="muted">−側のスイッチをOFFにすると電池給電と充電が停止します。USB接続中はUSBから動作します。</small></section></div>
<h2>設計データと確認結果</h2><p class="pass">KiCad DRC：違反0 · 未配線0 · 回路図との不一致0 / ERC：違反0</p><p>実物の嵌合、はんだ付け、動作と充電・無線通信は試作で確認してください。<a href="fit_template.svg" target="_blank">原寸の穴位置確認シート</a>も用意しました。</p>
<div class="files"><a href="../manufacturing/tracker_bridge_r1_gerbers.zip" download>製造用Gerber ZIP</a><a href="../tracker_bridge_r1_design_package.zip" download>設計・説明一式 ZIP</a><a href="../README.md">詳しい組立説明</a><a href="../validation/drc.txt">検査記録</a></div><footer>参照：<a href="https://wiki.seeedstudio.com/XIAO_BLE/">Seeed公式XIAO</a> / <a href="https://shironekya.booth.pm/items/6098975">白猫屋LSM6DSR</a> / ユーザー提供tracker wiring.pdf。回路・部品ライブラリはKiCad 10用。ブラウザ確認にソフトのインストールは不要です。</footer>
</main><script>document.querySelectorAll('button[data-src]').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('button[data-src]').forEach(x=>x.setAttribute('aria-selected','false'));b.setAttribute('aria-selected','true');document.querySelector('#view').src=b.dataset.src;document.querySelector('#view').alt=b.textContent;document.querySelector('#full').href=b.dataset.src;document.querySelector('#caption').textContent=b.dataset.cap}));</script></html>'''
(P/'index.html').write_text(page)
print('Created offline assembly preview and fit template')
