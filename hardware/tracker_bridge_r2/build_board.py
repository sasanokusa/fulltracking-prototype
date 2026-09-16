"""Generate the tracker interposer with KiCad's pcbnew API (KiCad 10).

No circuits are added to the modules. All board footprints are connectors.
Run using KiCad's bundled Python; see README.md for the verified command.
"""
from pathlib import Path
import json
import uuid
import pcbnew as p
import wx

app = wx.App(False)

ROOT = Path(__file__).resolve().parent
NAME = 'tracker_bridge_r2'
OUT = ROOT / 'design'
OUT.mkdir(exist_ok=True)
LIB = OUT / 'TrackerBridge.pretty'
LIB.mkdir(exist_ok=True)
board = p.BOARD()
board.GetDesignSettings().SetCopperLayerCount(2)
board.GetDesignSettings().SetBoardThickness(p.FromMM(1.6))
OX, OY = 50, 50

def v(x,y): return p.VECTOR2I(p.FromMM(x+OX), p.FromMM(y+OY))
def local(x,y): return p.VECTOR2I(p.FromMM(x), p.FromMM(y))
def uid(s): return str(uuid.uuid5(uuid.NAMESPACE_URL, 'tracker-bridge-r2/'+s))

net_names = ['GND', '+3V3', 'SPI_MOSI', 'SPI_MISO', 'SPI_SCK', 'SPI_CS', 'IMU_INT1', 'BAT_PLUS', 'BAT_MINUS']
nets = {}
for name in net_names:
    n=p.NETINFO_ITEM(board,'/'+name)
    board.Add(n)
    nets[name]=n

footprints = {}
pad_positions = {}

def text(s,x,y,size=.8,layer=p.F_SilkS):
    size=max(.8,size)
    t=p.PCB_TEXT(board); t.SetText(s);t.SetPosition(v(x,y));t.SetLayer(layer)
    t.SetTextSize(local(size,size));t.SetTextThickness(p.FromMM(.13))
    if layer == p.B_SilkS:t.SetMirrored(True)
    board.Add(t)

def line(a,b,layer=p.F_SilkS,width=.13):
    s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(v(*a));s.SetEnd(v(*b))
    s.SetLayer(layer);s.SetWidth(p.FromMM(width));board.Add(s)

def rect(x1,y1,x2,y2,layer=p.F_Fab):
    for a,b in [((x1,y1),(x2,y1)),((x2,y1),(x2,y2)),((x2,y2),(x1,y2)),((x1,y2),(x1,y1))]:line(a,b,layer,.1)

def fp(ref,value,x,y,pads,body,refpos=None):
    f=p.FOOTPRINT(board);f.SetReference(ref);f.SetValue(value)
    f.SetFPID(p.LIB_ID('TrackerBridge', ref+'_'+value))
    f.SetAttributes(p.FP_THROUGH_HOLE)
    f.SetPosition(v(x,y)); f.SetPath(p.KIID_PATH('/'+uid('sheet')+'/'+uid(ref)))
    f.Reference().SetPosition(v(*(refpos or (x,y-2))));f.Reference().SetTextSize(local(.8,.8));f.Reference().SetTextThickness(p.FromMM(.13))
    f.Value().SetVisible(False)
    for num,px,py,net in pads:
        d=p.PAD(f);d.SetNumber(str(num));d.SetAttribute(p.PAD_ATTRIB_PTH)
        d.SetShape(p.PAD_SHAPE_RECT if str(num)=='1' else p.PAD_SHAPE_CIRCLE)
        diameter=2.2 if ref in ('J2','J3','TP1','TP2') else 1.8
        d.SetSize(local(diameter,diameter));d.SetDrillSize(local(1,1))
        layers=p.LSET()
        for layer in [p.F_Cu,p.B_Cu,p.F_Mask,p.B_Mask]:layers.AddLayer(layer)
        d.SetLayerSet(layers)
        d.SetPosition(v(x+px,y+py))
        if net:d.SetNet(nets[net])
        else:
            pinname=('VBUS' if int(num)==14 else 'D'+str(int(num)-1)) if ref=='U1' else {'J1':{7:'OSDO'},'J4':{1:'OCS',2:'INT2',4:'SCX',5:'SDX'}}[ref][int(num)]
            nc=p.NETINFO_ITEM(board,f'unconnected-({ref}-{pinname}-Pad{num})')
            board.Add(nc);d.SetNet(nc)
        f.Add(d);pad_positions[ref+'.'+str(num)]=(x+px,y+py,net)
    # Courtyard encloses the connector pins; module envelope is documented in F.Fab.
    x1,y1,x2,y2=body
    for a,b in [((x1,y1),(x2,y1)),((x2,y1),(x2,y2)),((x2,y2),(x1,y2)),((x1,y2),(x1,y1))]:
        s=p.PCB_SHAPE(f);s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(v(x+a[0],y+a[1]));s.SetEnd(v(x+b[0],y+b[1]));s.SetLayer(p.F_CrtYd);s.SetWidth(p.FromMM(.05));f.Add(s)
    board.Add(f);footprints[ref]=f
    return f

# Top view, USB at the top; positions verified against Seeed's official DIP footprint.
xiao_pads=[]
for i in range(7):xiao_pads.append((i+1,-7.62,-7.62+i*2.54,'IMU_INT1' if i==1 else None))
for i,(num,net) in enumerate([(14,None),(13,'GND'),(12,'+3V3'),(11,'SPI_MOSI'),(10,'SPI_MISO'),(9,'SPI_SCK'),(8,'SPI_CS')]):
    xiao_pads.append((num,7.62,-7.62+i*2.54,net))
fp('U1','XIAO_nRF52840_headers',11,10.5,xiao_pads,(-9,-9,9,9),refpos=(11,9.5))
# Two physical IMU rows: 10.16 mm is a prototype candidate inferred from
# the user's approximate measurement and module photo, NOT a certified drawing.
fp('J1','IMU_main_1x07',25,4.88,[(7,0,-2.54,None)]+[(i+1,0,i*2.54,n) for i,n in enumerate(['+3V3','GND','SPI_SCK','SPI_MOSI','SPI_CS','SPI_MISO'])],(-1.3,-3.84,1.3,14),refpos=(29.7,2))
fp('J4','IMU_aux_1x05',35.16,4.88,[(i+1,0,i*2.54,n) for i,n in enumerate([None,None,'IMU_INT1',None,None])],(-1.3,-1.3,1.3,11.46),refpos=(35.16,17.7))
fp('J2','Battery_wire_1x02',27.3,25,[(1,0,0,'BAT_PLUS'),(2,2.54,0,'BAT_MINUS')],(-1.35,-1.35,3.89,1.35),refpos=(28.57,22.6))
fp('J3','Switch_wire_1x02',34.5,25,[(1,0,0,'BAT_MINUS'),(2,2.54,0,'GND')],(-1.35,-1.35,3.89,1.35),refpos=(35.77,22.6))
fp('TP1','Wire_to_XIAO_BATplus',22.7,23,[(1,0,0,'BAT_PLUS')],(-1.35,-1.35,1.35,1.35),refpos=(22.7,27))
fp('TP2','IMU_INT1_test',38,11.5,[(1,0,0,'IMU_INT1')],(-1.35,-1.35,1.35,1.35),refpos=(38,8.9))

routes=[]
def route(net,points,layer=p.F_Cu,width=.3):
    for a,b in zip(points,points[1:]):
        t=p.PCB_TRACK(board);t.SetStart(v(*a));t.SetEnd(v(*b));t.SetWidth(p.FromMM(width));t.SetLayer(layer);t.SetNet(nets[net]);board.Add(t)
    routes.append({'net':net,'points':points,'layer':'F.Cu' if layer==p.F_Cu else 'B.Cu','width':width})
def via(net,x,y):
    d=p.PCB_VIA(board);d.SetPosition(v(x,y));d.SetWidth(p.FromMM(.7));d.SetDrill(p.FromMM(.3));d.SetViaType(p.VIATYPE_THROUGH);d.SetLayerPair(p.F_Cu,p.B_Cu);d.SetNet(nets[net]);board.Add(d)

route('+3V3',[(18.62,7.96),(21.92,7.96),(25,4.88)],width=.5)
route('SPI_MOSI',[(18.62,10.5),(22,10.5),(24,12.5),(25,12.5)])
route('SPI_CS',[(18.62,18.12),(21.92,18.12),(25,15.04)])
route('SPI_SCK',[(18.62,15.58),(19.38,15.58),(25,9.96)],p.B_Cu)
route('SPI_MISO',[(18.62,13.04),(20,13.04),(21.5,14.54)])
via('SPI_MISO',21.5,14.54)
route('SPI_MISO',[(21.5,14.54),(24.54,17.58),(25,17.58)],p.B_Cu)
route('IMU_INT1',[(3.38,5.42),(5,5.42),(6.27,4.15),(20.5,4.15),(23.85,.8),(38,.8),(38,11.5)])
route('IMU_INT1',[(38,11.5),(36.7,11.5),(35.16,9.96)])
route('GND',[(18.62,5.42),(23,5.42),(25,7.42)],p.B_Cu,.5)
route('GND',[(25,7.42),(30,7.42),(32,9.42),(32,18),(37.04,23.04),(37.04,25)],p.B_Cu,.5)
route('BAT_PLUS',[(22.7,23),(24.7,25),(27.3,25)],width=.6)
route('BAT_MINUS',[(29.84,25),(34.5,25)],width=.6)

# L-shaped board; all through-holes stay on board and antenna extends beyond the lower edge.
outline=[(1,0),(39,0),(40,1),(40,28),(39,29),(22,29),(21,28),(21,20.8),(20,19.8),(1,19.8),(0,18.8),(0,1)]
for a,b in zip(outline,outline[1:]+outline[:1]):line(a,b,p.Edge_Cuts,.05)

# Prevent copper additions under the radio antenna in both layers.
ko=p.ZONE(board);ko.SetIsRuleArea(True);ko.SetLayerSet(p.LSET.AllCuMask());ko.SetDoNotAllowTracks(True);ko.SetDoNotAllowVias(True);ko.SetDoNotAllowZoneFills(True);ko.SetDoNotAllowPads(True);ko.SetDoNotAllowFootprints(False)
poly=ko.Outline();poly.NewOutline()
for x,y in [(5,17.2),(16.5,17.2),(16.5,21),(5,21)]:poly.Append(v(x,y).x,v(x,y).y)
board.Add(ko)

# Ground plane avoids the antenna rectangle. Signal ground return is also explicitly routed.
z=p.ZONE(board);z.SetNet(nets['GND']);z.SetLayer(p.B_Cu);z.SetLocalClearance(p.FromMM(.25));z.SetPadConnection(p.ZONE_CONNECTION_THERMAL);z.SetThermalReliefGap(p.FromMM(.25));z.SetThermalReliefSpokeWidth(p.FromMM(.3));z.SetMinThickness(p.FromMM(.2))
poly=z.Outline();poly.NewOutline()
for x,y in outline:poly.Append(v(x,y).x,v(x,y).y)
board.Add(z)

rect(2.1,0,19.9,21,p.F_Fab)
rect(6.5,-1.5,15.5,6.5,p.F_Fab)
rect(23.58,.96,36.58,18.96,p.F_Fab)
text('USB',11,1.3,.9)
text('XIAO',11,11,.9)
text('nRF52840',11,12.5,.75)
text('ANTENNA',10.8,18.45,.7)
text('KEEP CLEAR',10.8,16.7,.65)
text('LSM6DSR',30.4,6.15,.8)
text('CHIP UP',30.4,11.2,.8)
for i,s in enumerate(['3V3','GND','SCL','SDA','CS','SDO']):text(s,27.6,4.88+i*2.54,.6)
text('INT1',38,14,.65)
text('BAT+',22.7,25.35,.65)
text('+',27.3,27.2,.8);text('-',29.84,27.2,.8)
text('SW',35.77,27.2,.75)
text('TRACKER BRIDGE R2',30,20.55,.7)
text('3V3 ONLY',11,10,.85,p.B_SilkS)
text('PDF SPI / INT1=D1',11,12,.7,p.B_SilkS)
text('1S LiPo',31,22,.8,p.B_SilkS)

# Local footprint library and table make the project portable.
for ref,f in footprints.items():
    copy=p.FOOTPRINT(f);copy.SetPosition(local(0,0));copy.SetPath(p.KIID_PATH())
    copy.SetReference('REF**')
    p.PCB_IO_KICAD_SEXPR().FootprintSave(str(LIB),copy)
(OUT/'fp-lib-table').write_text('(fp_lib_table (lib (name "TrackerBridge")(type "KiCad")(uri "${KIPRJMOD}/TrackerBridge.pretty")(options "")(descr "Project connector footprints")))\n')
project={'meta':{'filename':NAME+'.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.2,'min_track_width':.25,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_via_annular_width':.15,'min_copper_edge_clearance':.3,'min_hole_clearance':.25,'min_silk_clearance':.1},'rule_severities':{'silk_over_copper':'warning'}}},'net_settings':{'classes':[{'name':'Default','clearance':.2,'track_width':.3,'via_diameter':.7,'via_drill':.3,'microvia_diameter':.3,'microvia_drill':.1,'bus_width':12,'wire_width':6}],'meta':{'version':3}}}
(OUT/(NAME+'.kicad_pro')).write_text(json.dumps(project,indent=2))
p.SaveBoard(str(OUT/(NAME+'.kicad_pcb')),board)
(OUT/'layout_manifest.json').write_text(json.dumps({'board_mm':[40,29],'thickness_mm':1.6,'outline':outline,'pads':pad_positions,'routes':routes,'uuid_sheet':uid('sheet'),'uuid_components':{r:uid(r) for r in footprints}},indent=2))
print('Created', OUT/(NAME+'.kicad_pcb'))
