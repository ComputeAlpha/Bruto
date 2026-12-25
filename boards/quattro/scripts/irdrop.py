# DC voltage drop of a supply net: rasterise its real copper, solve the resistor network.
# usage: irdrop.py board net srcx,srcy ref.pad:amps ...
import pcbnew,sys,numpy as np,shapely,scipy.sparse as sp,scipy.sparse.linalg as sl
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
b=pcbnew.LoadBoard(sys.argv[1]);net=sys.argv[2];G=.1;W,H=1020,536;LY=[pcbnew.F_Cu,pcbnew.In2_Cu,pcbnew.B_Cu];RS=[.5e-3,1.1e-3,.5e-3]   # ohm/sq: 1 oz outer, 0.5 oz inner
X,Y=np.meshgrid(np.arange(W)*G,np.arange(H)*G);M=np.zeros((3,H,W),bool)
def sh(ps):
    o=[]
    for i in range(ps.OutlineCount()):
        l=ps.Outline(i);p=Polygon([(l.CPoint(k).x/1e6-100,l.CPoint(k).y/1e6-46.66) for k in range(l.PointCount())]);o.append(p if p.is_valid else p.buffer(0))
    return o
S=[[],[],[]];V=[]
for t in b.GetTracks():
    if t.GetNetname()!=net:continue
    if t.GetClass()=='PCB_VIA':V.append((t.GetPosition().x/1e6-100,t.GetPosition().y/1e6-46.66))
    s=pcbnew.SHAPE_POLY_SET();t.TransformShapeToPolygon(s,pcbnew.F_Cu if t.GetClass()=='PCB_VIA' else t.GetLayer(),0,5000,pcbnew.ERROR_OUTSIDE)
    for i in range(3):
        if t.GetClass()=='PCB_VIA' or t.GetLayer()==LY[i]:S[i]+=sh(s)
pads={}
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname()!=net:continue
        l=[i for i in range(3) if p.IsOnLayer(LY[i])];q=p.GetPosition();pads[f.GetReference()+'.'+p.GetNumber()]=(l[0],q.x/1e6-100,q.y/1e6-46.66)
        s=pcbnew.SHAPE_POLY_SET();p.TransformShapeToPolygon(s,LY[l[0]],0,5000,pcbnew.ERROR_OUTSIDE)
        for i in l:S[i]+=sh(s)
        if p.GetDrillSize().x:V.append(pads[f.GetReference()+'.'+p.GetNumber()][1:])
for z in b.Zones():
    if z.GetNetname()==net and z.GetLayer() in LY:S[LY.index(z.GetLayer())]+=sh(z.GetFilledPolysList(z.GetLayer()))
for i in range(3):M[i]=shapely.contains_xy(unary_union(S[i]),X.ravel(),Y.ravel()).reshape(H,W)
idx=-np.ones(M.shape,int);idx[M]=np.arange(M.sum());N=M.sum();I=[];J=[];C=[]
for i in range(3):
    for a,c in((idx[i,:,:-1],idx[i,:,1:]),(idx[i,:-1],idx[i,1:])):
        m=(a>=0)&(c>=0);I.append(a[m]);J.append(c[m]);C.append(np.full(m.sum(),1/RS[i]))
near=lambda l,x,y:min(((abs(dx)+abs(dy),idx[l,int(round(y/G))+dy,int(round(x/G))+dx]) for dy in range(-3,4) for dx in range(-3,4) if 0<=int(round(y/G))+dy<H and 0<=int(round(x/G))+dx<W and idx[l,int(round(y/G))+dy,int(round(x/G))+dx]>=0),default=(9,-1))[1]
for x,y in V:
    n=[near(i,x,y) for i in range(3)]
    for a,c in((0,1),(1,2)):
        if n[a]>=0 and n[c]>=0:I.append([n[a]]);J.append([n[c]]);C.append([1/1.2e-3])
I=np.concatenate(I);J=np.concatenate(J);C=np.concatenate(C);A=sp.coo_matrix((np.r_[-C,-C,C,C],(np.r_[I,J,I,J],np.r_[J,I,I,J])),shape=(N,N)).tocsr()
sx,sy=map(float,sys.argv[3].split(','));src=near(1,sx,sy);r=np.zeros(N);probe=[]
for a in sys.argv[4:]:
    k,am=a.split(':');ks=[p for p in pads if p==k or (k.endswith('.') and p.startswith(k))]
    for p in ks:n=near(*pads[p]);r[n]-=float(am)/len(ks);probe.append((p,n))
_,lab=sp.csgraph.connected_components(A);keep=np.where(lab==lab[src])[0];mp=-np.ones(N,int);mp[keep]=np.arange(len(keep));A=A[keep][:,keep].tolil();s0=mp[src];A[s0,s0]+=1e6
v=sl.spsolve(A.tocsc(),r[keep]);out={}
for p,n in probe:out.setdefault(p.split('.')[0],[]).append(float('nan') if mp[n]<0 else -v[mp[n]]*1e3)
print(net,'drop mV:',{k:'%.0f..%.0f'%(min(x),max(x)) for k,x in out.items()},'pads cut off:',sum(mp[near(*q)]<0 for q in pads.values()))
