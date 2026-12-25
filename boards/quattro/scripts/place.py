import pcbnew,math,re,xml.etree.ElementTree as E,sys,json
S=sys.argv[1];B='/home/sunil/Bruto/boards/quattro/';LIB=B+'libraries/Bruto_Quattro.pretty';if len(sys.argv)<3:raise SystemExit('usage: place.py workdir out.kicad_pcb  (never point it at quattro.kicad_pcb: that board is routed)')
OUT=sys.argv[2]
OX,OY=100.0,46.66;mm=lambda v:int(round(v*1e6));V=lambda x,y:pcbnew.VECTOR2I(mm(x+OX),mm(y+OY));FC,BC=pcbnew.F_Cu,pcbnew.B_Cu
b=pcbnew.CreateEmptyBoard();b.SetCopperLayerCount(4);d=b.GetDesignSettings()
b.SetLayerName(pcbnew.In1_Cu,'GND');b.SetLayerName(pcbnew.In2_Cu,'PWR');b.SetLayerType(pcbnew.In1_Cu,pcbnew.LT_POWER);b.SetLayerType(pcbnew.In2_Cu,pcbnew.LT_MIXED)
r=E.parse(S+'/n.xml').getroot();nets={};pn={}
for n in r.find('nets'):
    ni=pcbnew.NETINFO_ITEM(b,n.get('name'));b.Add(ni);nets[n.get('name')]=ni
    for x in n:pn[x.get('ref'),x.get('pin')]=n.get('name')
fp={}
for c in r.find('components'):
    ref=c.get('ref');l=c.findtext('footprint').split(':')[1];f=pcbnew.FootprintLoad(LIB,l);f.SetFPID(pcbnew.LIB_ID('Bruto_Quattro',l));f.SetReference(ref);f.SetValue(c.findtext('value'))
    sp=c.find('sheetpath');f.SetPath(pcbnew.KIID_PATH(sp.get('tstamps')+c.findtext('tstamps').split()[0]));f.SetSheetname(sp.get('names'))
    for x in c.iter('field'):
        if x.get('name') in('LCSC','MPN','Manufacturer'):f.SetField(x.get('name'),x.text or '');q=f.GetField(x.get('name'));q.SetVisible(False);q.SetLayer(pcbnew.F_Fab)
    for k_,v_ in(('Description',c.findtext('description')),('Datasheet',c.findtext('datasheet'))):
        if v_ and v_!='~':f.SetField(k_,v_);q=f.GetField(k_);q.SetVisible(False);q.SetLayer(pcbnew.F_Fab)
    if any(p.get('name')=='dnp' for p in c.iter('property')):f.SetDNP(True)
    b.Add(f)
    for p in f.Pads():
        if (ref,p.GetNumber()) in pn:p.SetNet(nets[pn[ref,p.GetNumber()]])
    q=f.Reference();q.SetLayer(pcbnew.F_Fab);q.SetTextSize(pcbnew.VECTOR2I(mm(.5),mm(.5)));q.SetTextThickness(mm(.08));q.SetPosition(f.GetPosition());f.Value().SetVisible(False)
    if ref[0]=='H':q.SetVisible(False)
    fp[ref]=f
placed=set()
def P(ref,x,y,rot=0,back=False):
    f=fp[ref];f.SetPosition(V(x,y))
    if back and not f.IsFlipped():f.Flip(V(x,y),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(rot);placed.add(ref)
def PN(ref,x,y,net,side,back=False):      # 2-pad part, pad on `net` towards side
    for rot in(0,90,180,270):
        P(ref,x,y,rot,back);p=[p for p in fp[ref].Pads() if p.GetNetname()==net][0].GetPosition();dx,dy=p.x/1e6-OX-x,p.y/1e6-OY-y
        if {'l':dx<-.2,'r':dx>.2,'u':dy<-.2,'d':dy>.2}[side]:return
    raise SystemExit(ref)
# outline
t=pcbnew.LoadBoard('/usr/share/kicad/template/Arduino_Mega/Arduino_Mega.kicad_pcb')
for q in t.GetDrawings():
    if q.GetClass()=='PCB_SHAPE' and q.GetLayer()==pcbnew.Edge_Cuts:
        e=pcbnew.PCB_SHAPE(b,q.GetShape());e.SetLayer(pcbnew.Edge_Cuts);e.SetWidth(mm(.1))
        if q.GetShape()==pcbnew.SHAPE_T_ARC:e.SetArcGeometry(q.GetStart(),q.GetArcMid(),q.GetEnd())
        else:e.SetStart(q.GetStart());e.SetEnd(q.GetEnd())
        b.Add(e)
# headers, holes (Mega template)
for ref,x,y,a in(('J3',18.796,2.54,90),('J4',45.72,2.54,90),('J5',68.58,2.54,90),('J6',27.94,50.8,90),('J7',50.8,50.8,90),('J8',73.66,50.8,90),('J9',93.98,45.72,180)):P(ref,x,y,a)
for h,x,y in((1,15.24,2.54),(2,13.97,50.8),(5,90.17,2.54),(6,96.52,50.8)):P('H%d'%h,x,y)
# chips: 2x2 window, 3 mm between columns, 6 mm between rows so every core regulator (inductor included) is on top
CX=[45.0,58.0,45.0,58.0];CY=[19.4,19.4,35.4,35.4];SD=[-1,1,-1,1]   # SD = outer side
# (x,y,rot) relative to the chip. Sides facing another chip go to the back, under the pins they serve.
LEFT=dict(C9=(-7.3,-2.9,180),C3=(-7.3,-.2,180),C10=(-7.3,1.2,180));LEFTB=dict(C9=(-3.1,-1.7),C3=(-3.1,-.4),C10=(-3.1,1.8))
RIGHT=dict(R3=(7.4,-6.6,180),C7=(7.4,-5.45,0),C15=(7.3,-4.3,0),C8=(7.3,-3.15,0),C5=(7.3,-.5,0),C14=(7.3,.55,0),C13=(7.3,4.5,0))
RIGHTB=dict(C15=(3.1,-4.3),C8=(3.1,-3.25),C7=(3.1,-2.2),R3=(3.1,-1.15),C5=(3.1,-.1),C14=(3.1,.95),C13=(3.1,3.8))
BOT=dict(C4=(3.15,6.15,0),C11=(-3.75,6.15,180),C12=(-1.35,6.15,180));BOTB=dict(C11=(-2.6,3.3),C12=(-.6,3.3),C4=(.6,3.3))
TOP=dict(C1=(3.0,-6.06,0),C2=(3.0,-7.0,0),L1=(3.0,-8.65,0),C6=(5.2,-6.5,270),R2=(5.2,-8.35,270),C16=(-4.9,-6.3,180),C17=(-.93,-8.0,90))   # Raspberry Pi reference
for c,(cx,cy) in enumerate(zip(CX,CY)):
    n=100*(c+1);k=lambda s:s[0]+str(n+int(s[1:]));s=SD[c];P('U%d'%(n+1),cx,cy);G_=lambda q:[p.GetNetname() for p in fp[k(q)].Pads() if p.GetNetname()!='GND'][0]
    for D in((LEFT if s<0 else {}),(RIGHT if s>0 else {}),TOP):
        for q,(x,y,a) in D.items():P(k(q),cx+x,cy+y,a)
    if s>0:
        for q,(x,y) in LEFTB.items():PN(k(q),cx+x,cy+y,G_(q),'l',True)
    else:
        for q,(x,y) in RIGHTB.items():PN(k(q),cx+x,cy+y,'3V3' if q=='R3' else G_(q),'r',True)
    for q,(x,y) in BOTB.items():PN(k(q),cx+x,cy+y,G_(q),'d',True)
    if c<2:
        P(k('U2'),cx-3.7,cy-8.75,0);PN(k('C18'),cx-6.6,cy-8.7,'3V3','u');PN(k('R4'),cx-6.0,cy-7.9,'3V3','l',True)
    else:
        P(k('U2'),cx+10.95*s,cy-5.0,0 if s<0 else 180);PN(k('C18'),cx+10.95*s,cy-6.85,'3V3','r' if s<0 else 'l');PN(k('R4'),cx+10.95*s,cy-3.15,'3V3','l' if s<0 else 'r')
    PN(k('R6'),cx+1.66,cy+4.1,pn[k('U1'),'33'],'d',True);PN(k('R7'),cx+2.71,cy+4.1,pn[k('U1'),'34'],'d',True)
    if s<0:PN(k('C13'),cx+3.77,cy+3.45,'3V3','d',True)
    P('RGB%d'%(n+1),cx+6.7*s,cy+2.9,0);PN(k('C20'),cx+8.25*s,cy+2.9,'VBUS_F','u')
    P(k('U3'),cx+10.95*s,cy+2.6,0 if s<0 else 180);PN(k('C19'),cx+10.95*s,cy+.3,'VBUS_F','r' if s<0 else 'l');P(k('R5'),cx+10.95*s,cy+4.9,0 if s<0 else 180)
    P(k('D1'),cx+14.15*s,cy+2.6,90);PN(k('R1'),cx+14.15*s,cy+4.9,'3V3','l' if s<0 else 'r')
    P('J%d'%(n+1),89.45,26.67+8.2*(c-1.5),270)
# ring resistors at the driving pins, SWD resistors beside chip 0, test pads outside: all on the back
for l in range(4):
    a,bb=l,(l+1)%4
    for i in range(6):
        z=a if i<5 else bb;P('R%d'%(20+6*l+i),CX[z]-7.4,CY[z]+(-2.2+1.05*i if i<5 else 3.05),180 if i<5 else 0,True)
        P('TP%d'%(1+6*l+i),(35.55 if l in(0,2) else 31.35)-2.1*(i%2),CY[{0:0,1:2,2:2,3:0}[l]]-1.2+2.1*(i//2),0,True)
    P('R%d'%(44+l),37.6,CY[a if a in(0,2) else bb]+(4.1 if a in(0,2) else 5.15),0,True)
P('TP25',50.4,40.0,0,True);P('R48',52.8,40.0,0,True)
for c in(1,2,3):P('TP%d'%(25+c),CX[c]-4.9,CY[c]-5.6,0,True)
for i in range(11):P('TP%d'%(29+i),CX[1]+7.9+2.1*(i//6),CY[1]-5.2+2.1*(i%6),0,True)
# SWD/reset series resistors next to the chip they drive, out of the centre gap
for i in range(3):P('R%d'%(51-i),63.6,22.0+1.05*i,0,True);P('R%d'%(52+i),43.5+2.1*i,41.5,0,True);P('R%d'%(55+i),56.6+2.1*i,41.5,0,True)
# clock, centred on the row
P('U5',43.0,43.2,0);P('Y1',35.7,43.2,0);P('C15',32.9,43.2,90);P('R16',38.45,43.2,90)
P('C16',47.55,42.9,90)
for i,q in enumerate(('R17','R19','R18')):P(q,48.65+1.1*i,42.9,90)
# left edge: USB-C, reset, LED bar, boot, USB-A
P('J1',2.7,13.6,270);P('J2',10.2,40.3,270)
P('SW1',4.2,3.14,0);P('SW2',4.2,50.2,0)
for i in range(4):P('RGB%d'%(i+1),1.0,26.5+2.2*(i-1.5),180)
P('C18',2.7,21.1,0);P('U6',13.6,26.1,180);P('C17',13.6,28.6,0);P('R62',13.6,23.6,0)
P('LED2',5.2,24.4,0);P('R14',8.2,24.4,0);P('LED1',5.2,27.8,0);P('R15',8.2,27.8,0)
P('U1',12.4,13.6,0);P('R1',9.4,9.4,0);P('R2',9.4,18.3,0);P('R5',11.6,9.4,0);P('R6',11.6,18.3,0);P('C2',13.8,9.4,0);P('C3',13.8,18.3,0)
P('F1',18.2,19.2,90);P('C1',18.2,14.3,90)
# buck
P('U4',18.6,28.0,0);P('C10',18.3,25.0,180);P('C11',15.7,28.75,90);P('L1',16.9,32.4,0);P('C12',15.0,36.6,90);P('C13',17.1,36.6,90);P('C14',18.9,36.6,90);P('R12',20.2,31.6,90);P('R13',20.2,33.6,90)
# host port
P('U2',17.0,42.0,180);P('C4',20.2,42.0,90);P('R9',17.0,39.6,0);P('R7',14.6,39.6,0);P('R8',19.3,39.6,0);P('C5',18.0,45.8,0);P('C6',14.5,45.8,90);P('U3',22.6,46.2,90)
P('R3',CX[0]+1.0,CY[0]-7.6,90);P('R4',CX[0]+.04,CY[0]-7.6,90);P('R11',CX[1]+1.0,CY[0]-7.6,90);P('R10',CX[1]+.04,CY[0]-7.6,90)
P('R59',21.4,20.9,0);P('R58',9.9,20.0,0);P('R60',21.336,7.6,90);P('R61',18.796,7.6,90);
# indicators
hx={'D%d'%(7-i):45.72+2.54*i for i in range(8)}|{'D%d'%(13-i):28.956+2.54*i for i in range(6)}|{'D%d'%(14+i):68.58+2.54*i for i in range(8)}|{'A%d'%i:50.8+2.54*i for i in range(8)}|{'A%d'%(8+i):73.66+2.54*i for i in range(8)}
pins=['D%d'%i for i in range(54)]+['A%d'%i for i in range(16)]
LY=lambda row:26.67+2.15*(row-7.5)
for i in range(0,70,2):
    a,c=pins[i],pins[i+1];q='Q%d'%(i//2+1);R1=['R%d'%(500+i+j) for j in(0,1)];R2=['R%d'%(600+i+j) for j in(0,1)];L=['LED%d'%(10+i+j) for j in(0,1)]
    if a in hx:
        top=a[0]=='D';xc=(hx[a]+hx[c])/2;Y_=(lambda y:y) if top else(lambda y:53.34-y)
        x0=xc-2.3 if a=='D20' else xc;late=a in('A12','A14')
        P(q,x0,45.9 if late else Y_(7.45),90 if top else 270,True)
        for j,p in enumerate((a,c)):
            s_=1 if hx[p]>xc else -1
            P(L[j],hx[p],Y_(7.6),90 if top else 270)
            if late:PN(R1[j],x0+s_*1.7,48.5,'3V3','u',True);PN(R2[j],x0+s_*.65,48.5,p,'d',True)
            else:PN(R1[j],x0+s_*.65,Y_(10.0),'3V3','d' if top else 'u',True);PN(R2[j],x0+s_*.65,Y_(4.95),p,'u' if top else 'd',True)
    else:
        row=(int(a[1:])-22)//2;y=5.08+2.54*row
        P(q,88.2,y,0,True)
        for j,p in enumerate((a,c)):
            dy=(-.2,.75)[j] if row==0 else(-.62,.62)[j];PN(R1[j],85.8,y+dy,'3V3','l',True);PN(R2[j],90.8,y+dy,p,'r',True)
            P(L[j],(80.65,85.15)[j],LY(row),0)
# silkscreen
def txt(s,x,y,h=.8,rot=0,j=0,back=False,th=None):
    t=pcbnew.PCB_TEXT(b);t.SetText(s);t.SetPosition(V(x,y));t.SetLayer(pcbnew.B_SilkS if back else pcbnew.F_SilkS);t.SetMirrored(back);t.SetTextSize(pcbnew.VECTOR2I(mm(h),mm(h)));t.SetTextThickness(mm(th or max(.1,h*.15)));t.SetTextAngleDegrees(rot)
    t.SetHorizJustify({0:pcbnew.GR_TEXT_H_ALIGN_CENTER,-1:pcbnew.GR_TEXT_H_ALIGN_LEFT,1:pcbnew.GR_TEXT_H_ALIGN_RIGHT}[j]);b.Add(t)
GP={k:tuple(v) for k,v in json.load(open(B+'scripts/pinmap.json')).items()}
for p,x in hx.items():
    y1,y2=(4.55,5.55) if p[0]=='D' else(48.75,47.75);txt(p if len(p)<3 or p[0]=='D' else p,x,y1,.75);txt('%d.%d'%GP[p],x,y2,.7)
for n,x in(('SCL',18.796),('SDA',21.336)):txt(n,x,4.55,.75);txt('%d.%d'%GP['D21' if n=='SCL' else 'D20'],x,5.55,.7)
txt('AREF',23.876,4.55,.7);txt('GND',26.416,4.55,.75)
for i,n in enumerate(('NC','IOREF','RESET','3V3','5V','GND','GND','NC')):txt(n,27.94+2.54*i,48.9,.7,90,-1)
for row in range(16):
    y=5.08+2.54*row;e=22+2*row
    for j in(0,1):
        txt(str(e+j),(79.0,83.5)[j],LY(row),.8,0,1)
        if 3<row<15:p='D%d'%(e+j);txt('%s = %d.%d'%(p,*GP[p]),84.2,y-.55+1.1*j,.7,0,-1,True)
for i,q in enumerate(('PIN = CHIP.GPIO','D22-D31 = 1.26-1.35','D32-D42 = 2.0-2.10','D43 = 2.26','D44-D49 = 3.4-3.9','D50 = 3.0  D51 = 3.3','D52 = 3.2  D53 = 3.1','SWD 1=CLK 2=GND 3=DIO')):txt(q,16.0,20.5+1.5*i,.9,0,0,True)
for c,cx in enumerate(CX):
    txt('SWD %d'%c,89.45,26.67+8.2*(c-1.5)-4.1,.8)
txt('RESET',8.4,3.24,.8,0,-1);txt('BOOT',8.4,50.1,.8,0,-1);txt('PWR',5.2,25.75,.7);txt('USER',5.2,29.15,.7)
L_=pcbnew.FootprintLoad(LIB,'Logo_quattro_15.5mm');L_.SetFPID(pcbnew.LIB_ID('Bruto_Quattro','Logo_quattro_15.5mm'));L_.SetPosition(V(29.3,13.4));b.Add(L_)
txt('3V3 LOGIC',69.5,42.2,1.0)
miss=set(fp)-placed
if miss:print('UNPLACED',sorted(miss))
b.Save(OUT);print(len(fp),'placed')
