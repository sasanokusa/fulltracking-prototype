"""Package the rendered PNGs in a portable Japanese gallery; stdlib only."""
from pathlib import Path
import json, html, hashlib, zipfile, struct

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'preview/details'
NOTES = {
 '01_body_inside': ('body','電池の収納部、中央の仕切り、仕切り板の支持柱、USB開口、奥のスイッチ受けを確認できます。'),
 '02_body_bottom': ('body','四隅の六角形はM2ナットの受け。左右の長穴は装着バンド用です。底面のV4刻印も確認できます。'),
 '03_body_switch': ('body','小型スライドスイッチを載せる棚、左右と手前のストッパー、操作レバー用の開口を拡大しています。'),
 '04_body_deck_latch': ('body','本体の左壁にある仕切り板用の爪。切り込みで細い腕を設け、先端の張り出しで仕切り板を保持します。'),
 '05_body_screw_socket': ('body','ふたの位置決め突起を受ける円筒部分。V4では上部の壁厚を0.8 mmにし、下部とのつながりを斜面で補強しました。'),
 '06_deck_overview': ('deck','前側の固定爪2か所、後側の留め爪2か所、側面ガイド、基板の支持台、右端の差し込みタブをまとめて確認できます。'),
 '07_deck_rear_clips': ('deck','基板の後端を押さえる2つの爪と解除用の小さな出っ張り。周囲の切り込みが、爪を動かすための空間になっています。'),
 '08_deck_front_lips': ('deck','基板の前端を差し込む固定爪と、横位置を決めるガイド。斜面を付けた入口と、その下の基板を保持する段差が見えます。'),
 '09_deck_with_pcb': ('deck','仕切り板に中継基板、XIAO、LSM6DSRを配置した参考図です。緑色が中継基板、青色がIMU。電子部品は配置確認用の簡略モデルです。'),
 '10_lid_underside': ('lid','左右の留め爪、外周の差し込み縁、四隅の位置決め突起、仕切り板とスイッチの押さえを確認できます。'),
 '11_lid_snap': ('lid','ふたから下へ伸びる腕と先端の爪。本体の受けに掛かる形状です。取り外すときは本体の解除窓から内側へ押します。'),
 '12_lid_locator': ('lid','ふたのネジ穴の裏側。先端の細い斜面で本体の受けへ案内し、差し込み部で位置をそろえます。'),
 '13_lid_top': ('lid','XIAOのLEDを見る窓、USB側の逃げ、四隅のネジ頭用くぼみ、V4刻印。ふたの表面側から見た全体像です。'),
 '14_deck_body_fit': ('body','仕切り板を本体に固定した状態。右側のタブを受けに入れ、左側を爪で保持する構成です。電子部品とふたを非表示にしています。'),
}
views=json.loads((OUT/'views.json').read_text())
for v in views:
    v['group'],v['description']=NOTES[v['id']]
    p=OUT/v['file']
    raw=p.read_bytes()
    assert raw[:8]==b'\x89PNG\r\n\x1a\n',p
    assert struct.unpack('>II',raw[16:24])==(1800,1350),p
    v['sha256']=hashlib.sha256(raw).hexdigest()
(OUT/'views.json').write_text(json.dumps(views,ensure_ascii=False,indent=2)+'\n')
cards=[]
for v in views:
    e={k:html.escape(str(x),quote=True) for k,x in v.items()}
    cards.append(f'''<article data-group="{e['group']}">
      <a class="open-image" href="{e['file']}" data-title="{e['title']}" data-description="{e['description']}">
        <img src="{e['file']}" alt="{e['title']}" width="1800" height="1350" loading="lazy"></a>
      <div class="caption"><p class="number">DETAIL {e['id'][:2]}</p><h2>{e['title']}</h2><p>{e['description']}</p>
        <a class="download" href="{e['file']}" download>PNGを保存 ↗</a></div></article>''')
page='''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>V4 部品詳細レンダリング</title><style>
*{box-sizing:border-box}body{margin:0;background:#f2f3f1;color:#202925;font:15px/1.8 -apple-system,BlinkMacSystemFont,"Hiragino Kaku Gothic ProN",sans-serif}
header,main,nav,footer{max-width:1400px;margin:auto;padding:24px 32px}header{padding-top:48px;padding-bottom:20px}h1{font-size:32px;letter-spacing:.03em;margin:2px 0 8px;line-height:1.4}header p{margin:8px 0;color:#5e6962}.eyebrow{font-size:12px;font-weight:700;letter-spacing:.16em;color:#466f62}
nav{position:sticky;top:0;z-index:2;background:#f2f3f1ed;backdrop-filter:blur(12px);display:flex;align-items:center;gap:8px;padding-top:14px;padding-bottom:14px;border-top:1px solid #d9dfd9;border-bottom:1px solid #d9dfd9}
button{font:inherit;cursor:pointer}nav button{border:1px solid #cbd4cd;background:white;color:#344e41;border-radius:24px;padding:6px 20px}nav button[aria-pressed=true]{background:#264e3e;color:white;border-color:#264e3e}.count{margin-left:auto;font-size:13px;color:#5e6962}
main{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px;align-items:start;padding-top:28px}article{background:white;border-radius:12px;overflow:hidden;border:1px solid #dce1dc}article[hidden]{display:none}img{display:block;width:100%;height:auto}a.open-image{display:block;cursor:zoom-in}.caption{padding:20px 24px 24px}.number{font-size:11px;letter-spacing:.15em;color:#52705f;font-weight:700;margin:0}h2{font-size:19px;line-height:1.5;margin:5px 0 10px}.caption p:not(.number){margin:0 0 12px;color:#58625c}.download{color:#305f49;font-size:13px;text-underline-offset:4px}
footer{font-size:13px;color:#647167;padding-bottom:48px}dialog{padding:0;border:0;background:#1f2624;color:white;max-width:96vw;max-height:96vh;width:1500px;border-radius:10px}dialog::backdrop{background:#07100dda}dialog img{max-height:76vh;object-fit:contain;background:#62666b}dialog .dialogbar{padding:14px 22px;display:flex;gap:16px;align-items:center}dialog button{margin-left:auto;border:1px solid #7f8c84;border-radius:6px;background:transparent;color:white;padding:5px 16px}dialog p{margin:0;padding:0 22px 16px;color:#cdd7d0;font-size:13px}
@media(max-width:760px){header,main,nav,footer{padding-left:16px;padding-right:16px}header{padding-top:28px}h1{font-size:25px}main{grid-template-columns:1fr;gap:20px}nav{gap:5px}nav button{padding:5px 13px}.count{font-size:11px}.caption{padding:16px 18px 20px}}
</style><header><div class="eyebrow">TRACKER CASE / VERSION 4</div><h1>部品の形と、固定部分を見る。</h1><p>本体・仕切り板・ふたの詳細レンダリング14枚。画像を押すと拡大できます。</p><p>1800 × 1350 px PNG ／ V4設計データからBlenderで生成</p></header>
<nav aria-label="部品で絞り込む"><button data-filter="all" aria-pressed="true">すべて</button><button data-filter="body" aria-pressed="false">本体</button><button data-filter="deck" aria-pressed="false">仕切り板</button><button data-filter="lid" aria-pressed="false">ふた</button><span class="count">14枚</span></nav>
<main>'''+''.join(cards)+'''</main><footer>形状は既存のV4設計データと同じです。色は見やすさのための表示です。画像09の電子部品は配置確認用の簡略モデルで、部品形状の製造図ではありません。</footer>
<dialog><div class="dialogbar"><strong id="zoom-title"></strong><button id="close-dialog">閉じる ×</button></div><img id="zoom-image" alt=""><p id="zoom-description"></p></dialog>
<script>
const buttons=[...document.querySelectorAll('[data-filter]')],cards=[...document.querySelectorAll('article')];
buttons.forEach(b=>b.addEventListener('click',()=>{buttons.forEach(x=>x.setAttribute('aria-pressed',String(x===b)));let n=0;cards.forEach(c=>{c.hidden=b.dataset.filter!=='all'&&c.dataset.group!==b.dataset.filter;if(!c.hidden)n++});document.querySelector('.count').textContent=n+'枚'}));
const d=document.querySelector('dialog'),im=document.querySelector('#zoom-image');
document.querySelectorAll('.open-image').forEach(a=>a.addEventListener('click',e=>{if(!d.showModal)return;e.preventDefault();im.src=a.getAttribute('href');im.alt=a.dataset.title;document.querySelector('#zoom-title').textContent=a.dataset.title;document.querySelector('#zoom-description').textContent=a.dataset.description;d.showModal()}));
document.querySelector('#close-dialog').addEventListener('click',()=>d.close());d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close()}});
</script></html>'''
(OUT/'index.html').write_text(page)
readme=['V4 部品詳細レンダリング','=======================','','index.html をブラウザで開くと、画像一覧・拡大表示・部品別の絞り込みが使えます。','PNGはすべて1800×1350 pxです。','','既存V4の形状から生成した画像です。電子部品は配置確認用の簡略モデルです。','']
readme += [f"{v['file']}\n  {v['title']}\n  {v['description']}\n" for v in views]
(OUT/'README.txt').write_text('\n'.join(readme)+'\n')
source=ROOT/'design/tracker_case_v4.blend'
expected=(OUT/'source_sha256.txt').read_text().split()[0]
assert hashlib.sha256(source.read_bytes()).hexdigest()==expected,'Source .blend changed'
archive=ROOT.parent/'tracker_case_v4_detail_renders.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.iterdir()):
        if p.is_file():z.write(p,'V4_detail_renders/'+p.name)
print(json.dumps({'images':len(views),'resolution':[1800,1350],'source_unchanged':True,'gallery':str(OUT/'index.html'),'archive':str(archive),'zip_bytes':archive.stat().st_size},ensure_ascii=False,indent=2))
