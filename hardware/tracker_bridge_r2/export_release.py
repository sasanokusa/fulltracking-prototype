"""Validate the saved KiCad project, export manufacturing files, and package them."""
from pathlib import Path
import argparse, subprocess, shutil, zipfile, hashlib, json
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent
NAME='tracker_bridge_r2'
ap=argparse.ArgumentParser();ap.add_argument('--kicad-cli',default=shutil.which('kicad-cli'));args=ap.parse_args()
if not args.kicad_cli:raise SystemExit('Specify --kicad-cli /path/to/kicad-cli')
CLI=args.kicad_cli
pcb=ROOT/'design'/f'{NAME}.kicad_pcb'
sch=ROOT/'design'/f'{NAME}.kicad_sch'
val=ROOT/'validation';prev=ROOT/'preview';fab=ROOT/'manufacturing';gerb=fab/'gerbers'
for d in (val,prev,gerb):d.mkdir(exist_ok=True,parents=True)
def run(*cmd):
 r=subprocess.run([CLI,*map(str,cmd)],capture_output=True,text=True)
 if r.returncode:
  print(r.stdout,r.stderr);raise SystemExit(r.returncode)
 print('OK:', ' '.join(str(x) for x in cmd[:3]),flush=True)

run('pcb','drc','--refill-zones','--save-board','--all-track-errors','--schematic-parity','--exit-code-violations','-o',val/'drc.txt',pcb)
run('sch','erc','--exit-code-violations','-o',val/'erc.txt',sch)
run('sch','export','netlist','--format','kicadxml','-o',val/'schematic.net',sch)

# Independent reference table transcribed from the supplied PDF. Unlike the builder,
# this check starts with the schematic exporter result, not the layout manifest.
expected={
 '/+3V3':{('U1','12'),('J1','1')},
 '/GND':{('U1','13'),('J1','2'),('J3','2')},
 '/SPI_MOSI':{('U1','11'),('J1','4')},
 '/SPI_MISO':{('U1','10'),('J1','6')},
 '/SPI_SCK':{('U1','9'),('J1','3')},
 '/SPI_CS':{('U1','8'),('J1','5')},
 '/IMU_INT1':{('U1','2'),('TP2','1'),('J4','3')},
 '/BAT_PLUS':{('J2','1'),('TP1','1')},
 '/BAT_MINUS':{('J2','2'),('J3','1')},
}
root=ET.parse(val/'schematic.net').getroot()
actual={n.attrib['name']:{(p.attrib['ref'],p.attrib['pin']) for p in n.findall('node')} for n in root.findall('./nets/net')}
for net,nodes in expected.items():
 if actual.get(net)!=nodes:raise RuntimeError(f'PDF/power map mismatch: {net}: {actual.get(net)}')
assert len([n for n in actual if not n.startswith('unconnected-')])==9
assert not (expected['/GND'] & expected['/BAT_MINUS'])
(val/'pinmap_check.json').write_text(json.dumps({'result':'PASS','reference':'User wiring PDF + Seeed header numbering','checked_nets':{k:sorted(v) for k,v in expected.items()},'scope':'Passive board only. External module operation, battery and firmware not bench tested.'},indent=2))
print('OK: independent PDF connection and battery isolation check',flush=True)

layers='F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'
run('pcb','export','gerbers','--layers',layers,'--subtract-soldermask','-o',str(gerb)+'/',pcb)
run('pcb','export','drill','--format','excellon','--excellon-units','mm','--excellon-zeros-format','decimal','--excellon-separate-th','--generate-report','--report-path',val/'drill_report.txt','-o',str(gerb)+'/',pcb)
run('pcb','export','svg','--layers','F.Cu,B.Cu,F.Silkscreen,Edge.Cuts','--mode-single','--page-size-mode','2','--exclude-drawing-sheet','-o',prev/'copper.svg',pcb)
run('sch','export','svg','-o',prev,sch)
run('pcb','render','--width','1400','--height','1000','--side','top','--quality','high','-o',prev/'board_top.png',pcb)
run('pcb','render','--width','1400','--height','1000','--side','bottom','--quality','high','-o',prev/'board_bottom.png',pcb)

pth=(gerb/f'{NAME}-PTH.drl').read_text()
drills=[s for s in pth.splitlines() if s.startswith('X')]
assert len(drills)==33,(len(drills),'Expected 32 connector holes + 1 via')
assert 'C0.300' in pth and 'C1.000' in pth
with zipfile.ZipFile(fab/f'{NAME}_gerbers.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in sorted(gerb.iterdir()):
  if f.suffix in {'.gtl','.gbl','.gto','.gbo','.gts','.gbs','.gm1','.drl','.gbrjob'}:z.write(f,f.name)
(val/'SHA256SUMS.txt').write_text('\n'.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+str(f.relative_to(ROOT)) for f in [pcb,sch,fab/f'{NAME}_gerbers.zip'])+'\n')
print('Manufacturing ZIP ready. Electrical/mechanical bench validation remains a prototype step.',flush=True)
