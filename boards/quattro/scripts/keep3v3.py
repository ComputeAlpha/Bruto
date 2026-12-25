# base board + the 3V3 tracks/vias of a routed board, locked. usage: keep3v3.py base routed out
import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]);r=pcbnew.LoadBoard(sys.argv[2]);n=0;net=b.FindNet('3V3')
for t in r.GetTracks():
    if t.GetNetname()=='3V3' and not t.IsLocked():
        d=pcbnew.PCB_VIA(b) if t.GetClass()=='PCB_VIA' else pcbnew.PCB_TRACK(b)
        if t.GetClass()=='PCB_VIA':d.SetPosition(t.GetPosition());d.SetWidth(450000);d.SetDrill(200000)
        else:d.SetStart(t.GetStart());d.SetEnd(t.GetEnd());d.SetWidth(t.GetWidth());d.SetLayer(t.GetLayer())
        d.SetNet(net);d.SetLocked(True);b.Add(d);n+=1
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import bsave;bsave.finish(b,sys.argv[3]);print('kept',n)
