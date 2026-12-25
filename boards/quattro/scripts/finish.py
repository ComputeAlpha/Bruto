# power finishing: widen supply tracks, pours (F=GND, B=3V3), stitching vias. usage: finish.py in out [x,y,net extra vias...]
import sys
src=open(__file__.replace('finish.py','core.py')).read().split('sq=lambda')[0];exec(src)
import math
from shapely.geometry import Polygon,Point,LineString
from shapely.strtree import STRtree
from shapely.ops import unary_union
import shapely
for a in sys.argv[3:]:
    x,y,n=a.split(',');VIA(n,float(x),float(y))
LY=[F,I2,BK]
def sh(ps):
    o=[]
    for i in range(ps.OutlineCount()):
        l=ps.Outline(i);p=Polygon([(l.CPoint(k).x/1e6-OX,l.CPoint(k).y/1e6-OY) for k in range(l.PointCount())]);o.append(p if p.is_valid else p.buffer(0))
    return o
def poly(it,l):
    s=pcbnew.SHAPE_POLY_SET();it.TransformShapeToPolygon(s,l,0,5000,pcbnew.ERROR_OUTSIDE);return sh(s)
obs={l:[] for l in LY}
for f in b.GetFootprints():
    for p in f.Pads():
        for l in LY:
            if p.IsOnLayer(l):obs[l]+=[(g,p.GetNetname(),0) for g in poly(p,l)]
            elif p.GetDrillSize().x:
                s=pcbnew.SHAPE_POLY_SET();p.TransformHoleToPolygon(s,80000,5000,pcbnew.ERROR_OUTSIDE);obs[l]+=[(g,'#hole',0) for g in sh(s)]
        if p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH:
            s=pcbnew.SHAPE_POLY_SET();p.TransformHoleToPolygon(s,130000,5000,pcbnew.ERROR_OUTSIDE)
            for l in LY:obs[l]+=[(g,'#npth',0) for g in sh(s)]
for z in b.Zones():
    if z.GetLayer() in LY and not z.GetZoneName().startswith('PLANE'):obs[z.GetLayer()]+=[(g,z.GetNetname(),0) for g in sh(z.GetFilledPolysList(z.GetLayer()))]
sup=[]
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA':
        for l in LY:obs[l]+=[(g,t.GetNetname(),0) for g in poly(t,F)]
    elif t.GetNetname() in('3V3','VBUS_F') and not t.IsLocked() or (t.GetNetname()=='3V3' and t.GetWidth()<130000):sup.append(t)
    else:obs[t.GetLayer()]+=[(g,t.GetNetname(),0) for g in poly(t,t.GetLayer())]
TR={l:STRtree([o[0] for o in obs[l]]) for l in LY}
O=[(.35,.35),(96,.35),(98.65,3),(98.65,13),(101.25,15.5),(101.25,49.6),(98.65,52),(98.65,52.95),(.35,52.95)];edge=Polygon(O).exterior
done={l:[] for l in LY};wide=0;tot=0
ln=lambda t:LineString([(t.GetStart().x/1e6-OX,t.GetStart().y/1e6-OY),(t.GetEnd().x/1e6-OX,t.GetEnd().y/1e6-OY)])
rest=[(ln(t),t) for t in sup]
for g,t in rest:
    l,n=t.GetLayer(),t.GetNetname();d=edge.distance(g)
    for i in TR[l].query(g.buffer(.6)):
        o=obs[l][i]
        if o[1]!=n:d=min(d,o[0].distance(g)-.125)
    for g2,t2 in rest:
        if t2.GetLayer()==l and t2.GetNetname()!=n:d=min(d,g2.distance(g)-t2.GetWidth()/2e6-.125)
    w=math.floor(min(.5,2*d)*100)/100;tot+=g.length
    if w>.13:t.SetWidth(mm(w));wide+=g.length
print('supply track %.0f mm, widened %.0f mm'%(tot,wide))
for l,n,nm in((F,'GND','POUR_F'),(BK,'3V3','POUR_B')):
    Z(n,l,O,1,.15,False,nm);z=b.Zones()[-1] if hasattr(b.Zones(),'__getitem__') else None
for z in b.Zones():
    if z.GetZoneName().startswith('POUR'):z.SetThermalReliefGap(mm(.15));z.SetThermalReliefSpokeWidth(mm(.25))
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import bsave;tmp=sys.argv[2].replace('.kicad_pcb','_tmp.kicad_pcb');b=bsave.finish(b,tmp)
# stitching
fill={}
for z in b.Zones():
    if z.GetZoneName() in('POUR_F','POUR_B','PLANE_3V3'):fill[z.GetZoneName()]=unary_union(sh(z.GetFilledPolysList(z.GetLayer())))
hol=[];smd=[]
for f in b.GetFootprints():
    for p in f.Pads():
        q=p.GetPosition()
        if p.GetDrillSize().x:hol.append((q.x/1e6-OX,q.y/1e6-OY,p.GetDrillSize().x/2e6))
        else:smd+=poly(p,F if p.IsOnLayer(F) else BK)
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA':hol.append((t.GetPosition().x/1e6-OX,t.GetPosition().y/1e6-OY,t.GetDrillValue()/2e6))
ST=STRtree(smd);import numpy as np
def stitch(net,area,pitch):
    n=0;area=area;cand=[];x0,y0,x1,y1=area.bounds
    X,Y=np.meshgrid(np.arange(x0,x1,.15),np.arange(y0,y1,.15));m=shapely.contains_xy(area,X.ravel(),Y.ravel())
    P=np.c_[X.ravel()[m],Y.ravel()[m]];H=np.array(hol);own=[]
    for x,y in P:
        if np.any(np.hypot(H[:,0]-x,H[:,1]-y)<H[:,2]+.1+.28):continue
        if own and min(math.hypot(a-x,c-y) for a,c in own)<pitch:continue
        q=Point(x,y)
        if any(smd[i].distance(q)<.3 for i in ST.query(q.buffer(.3))):continue
        VIA(net,x,y);own.append((x,y));hol.append((x,y,.1));H=np.array(hol);n+=1
    print('stitch',net,n)
stitch('3V3',fill['POUR_B'].buffer(-.24).intersection(fill['PLANE_3V3'].buffer(-.24)).intersection(fill["POUR_F"].buffer(-.36)).difference(Polygon([(90,0),(102,0),(102,4.5),(90,4.5)])),2.0)
g3=unary_union([Point(x,y).buffer(.62) for x,y,_ in hol])
stitch('GND',fill['POUR_F'].buffer(-.24).intersection(fill['POUR_B'].buffer(-.36)).intersection(fill['PLANE_3V3'].buffer(-.36)).difference(g3),3.0)
b=bsave.finish(b,sys.argv[2]);os.remove(tmp);print('unconnected',b.GetConnectivity().GetUnconnectedCount(False))
