# board -> text for router.cpp. usage: r_export.py in.kicad_pcb out.txt
import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]);LINK=len(sys.argv)>3 # link mode: argv[1] is a routed board; join 3V3 by its real plane pieces
LY=[pcbnew.F_Cu,pcbnew.In2_Cu,pcbnew.B_Cu];E=pcbnew.ERROR_OUTSIDE
pt=lambda p:(p.x/1e6-100,p.y/1e6-46.66)
def polys(s):
    return [[pt(s.Outline(i).CPoint(k)) for k in range(s.Outline(i).PointCount())] for i in range(s.OutlineCount())]
nets={};items=[]   # items: net,kind,layermask,polyset per layer
def nid(n):return nets.setdefault(n,len(nets)+1)
VFZ=None
for z in b.Zones():
    if z.GetZoneName()=='PW_5V_IN2':VFZ=z.Outline()
def add(net,kind,mask,ps,ref='',own=None):items.append(dict(net=net,kind=kind,mask=mask,ps=ps,ref=ref,bb=ps.BBox(),own=own))
for f in b.GetFootprints():
    for p in f.Pads():
        m=sum(1<<i for i,l in enumerate(LY) if p.IsOnLayer(l));s=pcbnew.SHAPE_POLY_SET()
        npth=p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH
        if npth:
            p.TransformHoleToPolygon(s,200000,5000,E);m=7
        else:p.TransformShapeToPolygon(s,LY[0] if m&1 else LY[2],0,5000,E)
        if m==0:continue
        pth=p.GetDrillSize().x>0
        add(p.GetNetname(),'H' if npth else('P' if pth else 'S'),m,s,f.GetReference()+'.'+p.GetNumber(),p.GetPosition())
for t in b.GetTracks():
    if LINK and not t.IsLocked() and t.GetNetname()!='3V3':continue
    s=pcbnew.SHAPE_POLY_SET()
    if t.GetClass()=='PCB_VIA':t.TransformShapeToPolygon(s,LY[0],0,5000,E);add(t.GetNetname(),'V',7,s,own=t.GetPosition())
    else:t.TransformShapeToPolygon(s,t.GetLayer(),0,5000,E);add(t.GetNetname(),'T',1<<LY.index(t.GetLayer()),s)
for z in b.Zones():
    if z.GetZoneName().startswith('PLANE') or z.GetIsRuleArea():continue
    s=pcbnew.SHAPE_POLY_SET(z.Outline());add(z.GetNetname(),'Z',1<<LY.index(z.GetLayer()),s)
if LINK:
    for z in b.Zones():
        if z.GetNetname()=='3V3' and z.GetZoneName().startswith(('PLANE','POUR')):
            f=z.GetFilledPolysList(z.GetLayer())
            for i in range(f.OutlineCount()):
                s=pcbnew.SHAPE_POLY_SET();s.AddOutline(f.Outline(i));add('3V3','I',1<<LY.index(z.GetLayer()),s)
par=list(range(len(items)))
def find(a):
    while par[a]!=a:par[a]=par[par[a]];a=par[a]
    return a
by={}
for i,it in enumerate(items):
    if it['net']:by.setdefault(it['net'],[]).append(i)
for n,L in by.items():
    for a in range(len(L)):
        for c in range(a):
            A,C=items[L[a]],items[L[c]]
            if A['mask']&C['mask'] and find(L[a])!=find(L[c]) and A['bb'].Intersects(C['bb']) and A['ps'].Collide(C['ps'],0):par[find(L[a])]=find(L[c])
o=open(sys.argv[2],'w');cls={n:b.FindNet(n).GetNetClassName() for n in by}
ol=pcbnew.SHAPE_POLY_SET();b.GetBoardPolygonOutlines(ol,False)
q=polys(ol)[0];o.write('EDGE %d %s\n'%(len(q),' '.join('%.4f %.4f'%p for p in q)))
q=polys(VFZ)[0];o.write('VFZ %d %s\n'%(len(q),' '.join('%.4f %.4f'%p for p in q)))
for n,L in by.items():
    cl={}
    for i in L:cl.setdefault(find(i),[]).append(i)
    pl={'GND':1,'3V3':0 if LINK else 2,'VBUS_F':3}.get(n,0);o.write('NET %d %s %d %s\n'%(nid(n),n.replace(' ','_'),pl,cls[n].split(',')[0]))
    for k,(r,M) in enumerate(cl.items()):
        for i in M:items[i]['cl']=k
        sat=0
        if pl:
            for i in M:
                if items[i]['kind'] in'VP':
                    inn=VFZ.Contains(items[i]['own'])
                    if pl==1 or(pl==2 and not inn) or(pl==3 and inn):sat=1
        o.write('CL %d %d %d %d\n'%(nid(n),k,sat,any(items[i]['kind'] in'SP' for i in M)))
for it in items:
    if it['kind']=='I':continue
    for q in polys(it['ps']):
        o.write('IT %d %d %s %d %s %d %s\n'%(nid(it['net']) if it['net'] else 0,it.get('cl',-1),it['kind'],it['mask'],it['ref'] or '-',len(q),' '.join('%.4f %.4f'%p for p in q)))
print(len(items),'items',len(by),'nets')
