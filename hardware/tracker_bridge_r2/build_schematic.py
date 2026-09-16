"""Generate a self-contained KiCad schematic of the passive connector board."""
from pathlib import Path
import json, uuid

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'design'
NAME='tracker_bridge_r2'
M=json.loads((OUT/'layout_manifest.json').read_text())
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'tracker-bridge-sch/'+s))
def q(s):return json.dumps(s)
def effects(size=1.27,justify='',hide=False):
 return f'(effects (font (size {size} {size})){" (justify "+justify+")" if justify else ""}{" (hide yes)" if hide else ""})'

components=[
 {'ref':'U1','value':'XIAO_nRF52840_headers','lib':'XiaoHeaders','at':(63.5,63.5),'w':12.7,'h':10.16,
  'pins':[(str(i+1),'D'+str(i),-17.78,7.62-i*2.54,0) for i in range(7)]+[(str(14-i),s,17.78,7.62-i*2.54,180) for i,s in enumerate(['VBUS','GND','3V3','D10 / MOSI','D9 / MISO','D8 / SCK','D7 / CS'])]},
 {'ref':'J1','value':'IMU_main_1x07','lib':'IMU7','at':(147.32,63.5),'w':7.62,'h':10.16,
  'pins':[('7','OSDO',-12.7,8.89,0)]+[(str(i+1),s,-12.7,6.35-i*2.54,0) for i,s in enumerate(['3V3','GND','SCL / SPC','SDA / SDI','CS','SDO'])]},
 {'ref':'J4','value':'IMU_aux_1x05','lib':'IMU5','at':(203.2,63.5),'w':7.62,'h':7.62,'pins':[(str(i+1),s,-12.7,5.08-i*2.54,0) for i,s in enumerate(['OCS','INT2','INT1','SCX','SDX'])]},
 {'ref':'TP2','value':'IMU_INT1_test','lib':'IMU_INT1','at':(147.32,86.36),'w':7.62,'h':2.54,'pins':[('1','INT1',-12.7,0,0)]},
 {'ref':'TP1','value':'Wire_to_XIAO_BATplus','lib':'XIAO_BATplus','at':(63.5,119.38),'w':7.62,'h':2.54,'pins':[('1','BAT+',-12.7,0,0)]},
 {'ref':'J2','value':'Battery_wire_1x02','lib':'Battery2','at':(119.38,119.38),'w':7.62,'h':5.08,'pins':[('1','LiPo +',-12.7,1.27,0),('2','LiPo -',-12.7,-1.27,0)]},
 {'ref':'J3','value':'Switch_wire_1x02','lib':'Switch2','at':(172.72,119.38),'w':7.62,'h':5.08,'pins':[('1','BAT -',-12.7,1.27,0),('2','GND',-12.7,-1.27,0)]}
]
def definition(c,qualified=True):
 n=c['lib'];w,h=c['w'],c['h'];full='TrackerBridge:'+n if qualified else n
 s=f'''(symbol {q(full)} (pin_names (offset 0.762)) (in_bom yes) (on_board yes)
  (property "Reference" {q(c['ref'])} (at 0 {h+2.54} 0) {effects()})
  (property "Value" {q(c['value'])} (at 0 {-h-2.54} 0) {effects(1.0)})
  (property "Footprint" {q('TrackerBridge:'+c['ref']+'_'+c['value'])} (at 0 0 0) {effects(hide=True)})
  (symbol {q(n+'_0_1')} (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol {q(n+'_1_1')}'''
 for num,name,x,y,angle in c['pins']:
  s+=f'(pin passive line (at {x:.4f} {y:.4f} {angle}) (length 5.08) (name {q(name)} {effects(1.0)}) (number {q(num)} {effects(1.0)}))'
 return s+'))'

root_uuid=M['uuid_sheet']
s=f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid "{root_uuid}") (paper "A4")
(title_block (title "Tracker bridge - XIAO nRF52840 + Shironekoya LSM6DSR") (date "2026-09-14") (rev "R2")
(comment 1 "Passive carrier. MCU / IMU / charger are external assembled modules.")
(comment 2 "PDF wiring preserved. IMU uses 7 + 5 pins. Row spacing 10.16 mm: verify physical fit before fabrication."))
(lib_symbols {''.join(definition(c) for c in components)})
'''
for c in components:
 x,y=c['at'];ref=c['ref'];fp='TrackerBridge:'+ref+'_'+c['value'];su=M['uuid_components'][ref]
 s+=f'''(symbol (lib_id {q('TrackerBridge:'+c['lib'])}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{su}")
 (property "Reference" {q(ref)} (at {x} {y-c['h']-3.81} 0) {effects()})
 (property "Value" {q(c['value'])} (at {x} {y-c['h']-1.27} 0) {effects(.9)})
 (property "Footprint" {q(fp)} (at {x} {y} 0) {effects(hide=True)})
 (instances (project {q(NAME)} (path "/{root_uuid}" (reference {q(ref)}) (unit 1)))))
'''
 for num,_,px,py,angle in c['pins']:
  gx,gy=round(x+px,4),round(y-py,4)
  key=ref+'.'+num;net=M['pads'][key][2]
  if not net:
   s+=f'(no_connect (at {gx} {gy}) (uuid "{uid(key+"nc")}"))\n';continue
  # Small wires ending in matching local net labels are intentional named connections.
  dx=7.62 if angle==180 else -10.16;lx=round(gx+dx,4)
  s+=f'(wire (pts (xy {gx} {gy}) (xy {lx} {gy})) (stroke (width 0) (type default)) (uuid "{uid(key+"wire")}"))\n'
  s+=f'(label {q(net)} (at {lx} {gy} 0) {effects(1.0,"left bottom")} (uuid "{uid(key+"label")}"))\n'

notes=[
 (30.48,30.48,'R2 / PASSIVE TRACKER CARRIER',2.54),
 (30.48,36.83,'3.3 V SPI: D10 > SDA, D9 > SDO, D8 > SCL, D7 > CS, D1 > INT1',1.27),
 (116.84,91.44,'J4.3 = INT1. OSDO / OCS / INT2 / SCX / SDX remain unconnected.',1.1),
 (30.48,101.6,'BATTERY PATH (external XIAO charger, 1-cell protected LiPo)',1.52),
 (30.48,137.16,'J2.1 -> TP1 -> XIAO BAT+ (underside wire).',1.27),
 (30.48,142.24,'J2.2 -> J3.1 -> external switch -> J3.2 -> XIAO GND.',1.27),
 (30.48,147.32,'XIAO BAT- is GND. Switch OFF disconnects battery and charging; USB can still power the tracker.',1.27),
 (30.48,152.4,'Do not connect BAT+ to 3V3 or VBUS. Verify actual battery polarity before soldering.',1.27),
 (30.48,160.02,'Connector-only schematic: no new regulator, charger, level shifter or protection IC.',1.1),
 (30.48,165.1,'Prototype: print the IMU fit coupon first. See README for physical orientation.',1.1),
]
for i,(x,y,t,size) in enumerate(notes):s+=f'(text {q(t)} (at {x} {y} 0) {effects(size,"left")} (uuid "{uid("note"+str(i))}"))\n'
s+='(embedded_fonts no))\n'
(OUT/(NAME+'.kicad_sch')).write_text(s)
(OUT/'TrackerBridge.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+''.join(definition(c,False) for c in components)+')\n')
(OUT/'sym-lib-table').write_text('(sym_lib_table (lib (name "TrackerBridge")(type "KiCad")(uri "${KIPRJMOD}/TrackerBridge.kicad_sym")(options "")(descr "Passive module connectors")))\n')
print('Created schematic')
