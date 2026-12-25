# critical copper: chip cores (regulator, core ring, decoupling). usage: core.py in out
import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]);mm=lambda v:int(round(v*1e6));OX,OY=100.,46.66;V=lambda x,y:pcbnew.VECTOR2I(mm(x+OX),mm(y+OY))
F,I2,BK=pcbnew.F_Cu,pcbnew.In2_Cu,pcbnew.B_Cu;N=lambda n:b.FindNet(n)
def T(net,l,w,*pts):
    for a,c in zip(pts,pts[1:]):
        if a==c:continue
        t=pcbnew.PCB_TRACK(b);t.SetStart(V(*a));t.SetEnd(V(*c));t.SetWidth(mm(w));t.SetLayer(l);t.SetNet(N(net));t.SetLocked(True);b.Add(t)
def VIA(net,x,y,d=.45,h=.2):
    v=pcbnew.PCB_VIA(b);v.SetPosition(V(x,y));v.SetWidth(mm(d));v.SetDrill(mm(h));v.SetNet(N(net));v.SetLocked(True);b.Add(v)
def Z(net,l,pts,prio,clr=.15,solid=True,name='',minw=.15):
    z=pcbnew.ZONE(b);z.SetLayer(l);z.SetNet(N(net));z.AddPolygon(pcbnew.VECTOR_VECTOR2I([V(*p) for p in pts]));z.SetAssignedPriority(prio);z.SetLocalClearance(mm(clr));z.SetMinThickness(mm(minw))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL);z.SetZoneName(name);z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS);b.Add(z)
sq=lambda cx,cy,r:[(cx-r,cy-r),(cx+r,cy-r),(cx+r,cy+r),(cx-r,cy+r)]
CX=[45.,58.,45.,58.];CY=[19.4,19.4,35.4,35.4]
for c,(cx,cy) in enumerate(zip(CX,CY)):
    A=lambda *p:[(cx+x,cy+y) for x,y in p];t=lambda net,l,w,*p:T(net,l,w,*A(*p));v=lambda net,x,y,**k:VIA(net,cx+x,cy+y,**k)
    D,AV,AD,LX=['/mcu%d/%s'%(c,q) for q in('DVDD','VREG_AVDD','ADC_AVDD','VREG_LX')];outer_left=c in(0,2);P='3V3'
    for i in(-1.2,0,1.2):
        for j in(-1.2,0,1.2):v('GND',i,j)
    Z(D,F,sq(cx,cy,2.6),13,.2,name='CORE%d'%c);Z('GND',BK,A((-2.95,-2.95),(2.95,-2.95),(2.95,2.1),(1.15,2.1),(1.15,2.95),(-2.95,2.95)),12,.15,name='CGND%d'%c)
    # IOVDD pins drop to the 3V3 plane just inside the pad row
    for x,y,vx,vy in((-4.95,-2.2,-4.25,-2.2),(-4.95,1.8,-4.25,1.8),(4.95,-3.8,4.25,-3.8),(4.95,.2,4.2,.35),(4.95,3.8,4.2,3.62),(-2.6,4.95,-2.6,4.25),(-.6,4.95,-.6,4.25),(-2.2,-4.95,-2.2,-4.25),(.6,-4.95,.8,-3.75),(1.0,-4.95,.8,-3.75)):
        if abs(x)>4.9:t(P,F,.2,(x,y),(x*4.6/4.95,y),(vx,vy))
        else:t(P,F,.2,(x,y),(x,y*4.6/4.95),(vx,vy))
        if (x,y)!=(1.0,-4.95):v(P,vx,vy)
    # 3V3 band under the chip, just outside the core area, tying the IOVDD pins together (broken only where DVDD crosses)
    r=2.94;w=.25
    t(P,F,.2,(-4.25,-2.2),(-r,-2.2));t(P,F,.2,(-2.2,-4.25),(-2.2,-r));t(P,F,.2,(.8,-3.75),(.8,-r));t(P,F,w,(-r,-2.2),(-r,-r),(.8,-r))
    t(P,F,.2,(4.25,-3.8),(3.45,-3.45),(r,-r))
    t(P,F,w,(.8,-r),(r,-r));t(P,F,.2,(1.99,-3.75),(1.99,-r))
    t(P,F,.2,(4.2,.35),(r,.35));t(P,F,w,(r,.35),(r,r));t(P,F,.2,(4.2,3.62),(3.62,3.62),(r,r))
    t(P,F,.2,(-.6,4.25),(-.6,r));t(P,F,.2,(-2.6,4.25),(-2.6,r));t(P,F,w,(-.6,r),(-r,r),(-r,1.8));t(P,F,.2,(-r,1.8),(-4.25,1.8))
    # DVDD pins to the core ring
    t(D,F,.2,(-4.95,-.2),(-2.3,-.2));t(D,F,.2,(4.95,-.2),(2.3,-.2));t(D,F,.2,(.6,4.95),(.6,2.3));v(D,.6,4.25);t(D,BK,.2,(.6,4.25),(.6,3.78))
    t(P,BK,.2,(-2.6,4.25),(-2.6,3.78));t(P,BK,.2,(-.6,4.25),(-.6,3.78))
    if outer_left:      # left caps on top, right caps on the back
        t(P,F,.15,(-4.95,-2.2),(-6.0,-2.2),(-6.7,-2.9),(-6.82,-2.9));t(D,F,.2,(-4.95,-.2),(-6.82,-.2));t(P,F,.15,(-4.95,1.8),(-6.0,1.8),(-6.6,1.2),(-6.82,1.2))
        v(D,4.25,-.25);t(D,BK,.2,(4.25,-.25),(3.58,-.1));t(P,BK,.2,(4.2,.35),(3.58,.95));t(P,BK,.2,(4.25,-3.8),(3.58,-4.3));t(P,BK,.2,(4.2,3.62),(3.85,3.93))
        t(AD,F,.15,(4.95,-3.4),(4.55,-3.4),(4.2,-3.23));v(AD,4.2,-3.23);t(AD,BK,.2,(4.2,-3.23),(3.58,-3.25),(3.58,-2.2));t(AD,BK,.15,(3.58,-2.2),(3.1,-1.68),(2.62,-1.15))
    else:
        v(D,-4.25,-.2);t(D,BK,.2,(-4.25,-.2),(-3.58,-.4));t(P,BK,.2,(-4.25,-2.2),(-3.58,-1.7));t(P,BK,.2,(-4.25,1.8),(-3.58,1.8))
        t(D,F,.15,(4.95,-.2),(6.3,-.2),(6.6,-.5),(6.82,-.5));t(P,F,.15,(4.95,.2),(6.3,.2),(6.65,.55),(6.82,.55));t(P,F,.15,(4.95,3.8),(5.3,3.8),(6.0,4.5),(6.82,4.5));t(P,F,.15,(4.95,-3.8),(6.1,-3.8),(6.6,-4.3),(6.82,-4.3))
        t(AD,F,.15,(4.95,-3.4),(6.0,-3.4),(6.25,-3.15),(6.82,-3.15),(7.3,-3.3),(7.3,-5.0),(6.92,-5.4),(6.89,-6.6))
    if True:            # Raspberry Pi reference regulator
        Z('GND',F,A((3.3,-4.6),(3.3,-6.3),(3.45,-6.3),(3.45,-6.75),(3.3,-6.75),(3.3,-7.25),(4.1,-7.25),(4.4,-6.95),(4.4,-6.2),(3.5,-5.3),(3.5,-4.6)),14,.15,name='SMPS_GND%d'%c)
        Z(LX,F,A((2.9,-4.6),(2.9,-5.4),(2.85,-5.45),(2.85,-7.6),(3.35,-8.1),(3.35,-9.5),(4.05,-9.5),(4.05,-7.8),(3.75,-7.5),(3.3,-7.5),(3.15,-7.35),(3.15,-5.45),(3.1,-5.4),(3.1,-4.6)),15,.12,name='SMPS_LX%d'%c,minw=.1);t(LX,F,.15,(3.0,-4.95),(3.0,-7.4),(3.6,-8.0),(3.6,-8.6))
        Z(D,F,A((2.65,-6.75),(2.65,-9.5),(1.95,-9.5),(1.95,-7.7),(2.25,-7.4),(2.25,-7.25),(2.05,-7.25),(1.85,-7.45),(1.65,-7.45),(1.4,-7.2),(1.4,-6.55),(1.6,-6.35),(1.8,-6.35),(2.0,-6.55),(2.55,-6.55),(2.55,-6.75)),16,.15,name='SMPS_1V1_%d'%c)
        Z(P,F,A((2.5,-4.15),(2.5,-5.55),(2.25,-5.8),(2.25,-6.3),(2.7,-6.3),(2.7,-4.15)),17,.15,name='SMPS_3V3_%d'%c)
        t(P,F,.2,(2.6,-4.95),(2.6,-4.1),(1.99,-3.75));v(P,1.99,-3.75);v('GND',4.1,-6.95);v('GND',4.1,-6.35);v('GND',4.8,-5.3);t('GND',F,.4,(5.2,-6.02),(5.2,-5.7),(4.8,-5.3))
        t(D,F,.15,(2.2,-4.9),(2.175,-5.5),(1.9,-5.8),(1.9,-6.9),(1.75,-7.15))
        v(D,1.75,-6.6);v(D,1.75,-7.2);v(D,1.7,-2.3);t(D,BK,.4,(1.75,-7.2),(1.75,-6.4),(1.43,-6.0),(1.43,-2.6),(1.7,-2.3))
        t(AV,F,.2,(5.2,-7.84),(5.2,-6.98));t(AV,F,.15,(5.2,-6.98),(4.64,-6.42),(4.64,-5.89),(3.8,-5.05))
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import bsave;bsave.finish(b,sys.argv[2])
