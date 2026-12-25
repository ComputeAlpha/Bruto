# apply router.cpp result: r_import.py in.kicad_pcb result.txt out.kicad_pcb
import pcbnew,sys
LOCK=len(sys.argv)>4
b=pcbnew.LoadBoard(sys.argv[1]);L=[pcbnew.F_Cu,pcbnew.In2_Cu,pcbnew.B_Cu];V=lambda x,y:pcbnew.VECTOR2I(int(round((float(x)+100)*1e6)),int(round((float(y)+46.66)*1e6)))
names={str(n).replace(' ','_'):str(n) for n in b.GetNetsByName().keys()};bad=[]
for l in open(sys.argv[2]):
    q=l.split()
    if q[0]=='NET':
        net=b.GetNetsByName()[names[q[1]]]
        if q[2]!='0' or q[3]!='0':bad.append(' '.join(q[1:]))
    elif q[0]=='V':
        v=pcbnew.PCB_VIA(b);v.SetPosition(V(q[1],q[2]));v.SetWidth(450000);v.SetDrill(200000);v.SetNet(net);v.SetLocked(LOCK);b.Add(v)
    else:
        p=[V(q[i],q[i+1]) for i in range(3,len(q),2)]
        for a,c in zip(p,p[1:]):
            t=pcbnew.PCB_TRACK(b);t.SetStart(a);t.SetEnd(c);t.SetWidth(127000);t.SetLayer(L[int(q[1])]);t.SetNet(net);t.SetLocked(LOCK);b.Add(t)
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import bsave;b=bsave.finish(b,sys.argv[3])
print('bad nets',len(bad),bad[:40]);print('tracks',len(b.GetTracks()),'unconnected',b.GetConnectivity().GetUnconnectedCount(False))
