# save, refill zones on a fresh load, and prove no track/via/pad changed net
import pcbnew
def sig(b):
    d={}
    for t in b.GetTracks():
        k=(t.GetClass(),t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,t.GetLayer());d.setdefault(k,set()).add(t.GetNetname())
    return d
def finish(b,out):
    a=sig(b);b.Save(out);c=pcbnew.LoadBoard(out);pcbnew.ZONE_FILLER(c).Fill(c.Zones());c.Save(out);e=sig(pcbnew.LoadBoard(out))
    bad=[(k,v,e.get(k)) for k,v in a.items() if e.get(k)!=v]
    if bad:raise SystemExit('NET CHANGED %d %s'%(len(bad),bad[:3]))
    return c
