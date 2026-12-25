"""JLCPCB BOM + CPL.  fab.py <board> <outdir>
Rotation/centre: each footprint is fitted, pad by pad, to the LCSC/EasyEDA outline of the part in libraries/.
Back side: rotation = 180 - KiCad angle (rule used by the Bouni and bennymeg JLCPCB plugins)."""
import sys,csv,re,math,collections,pcbnew
B='/home/sunil/Bruto/boards/';Q=B+'quattro/libraries/LCSC.pretty/';D=B+'bruto-duodlx/libraries/LCSC.pretty/'
OUT={'C668868':Q+'SOD-323_L1.8-W1.3-LS2.5-RD','C883162':Q+'F1812','C456018':Q+'USB-A-TH_AF-WJDG','C98361':Q+'IND-SMD_L4.0-W4.0',
'C5349953':Q+'LED-SMD_4P-L1.0-W1.0-TL_XL-1010RGBC-WS2812B','C5280582':Q+'OSC-SMD_4P-L3.2-W2.5-BL','C1855734':Q+'TSSOP-8_L4.4-W3.0-P0.65-LS6.4-TL',
'C141836':Q+'SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BR','C55266':Q+'SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BR','C7484':D+'SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BR',
'C7519':D+'SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BL','C232839':D+'SC-70-6_L2.2-W1.3-P0.65-LS2.2-BL','C39843328':D+'QFN-80_L10.0-W10.0-P0.40-TL-EP3.4',
'C3040877':D+'USON-8_L3.0-W2.0-P0.50-BL-EP','C165948':D+'USB-C_SMD-TYPE-C-31-M-12_1','C42411119':D+'IND-SMD_L2.0-W1.6_AOTA-B201610S3R3-101-T',
'C2897373':D+'HDR-TH_10P-P2.54-V-F','C2897371':D+'HDR-TH_8P-P2.54-V-F','C965852':D+'LED-SMD_L1.6-W0.8-FD_GREEN-1','C965853':D+'LED0603-R-RD_BLUE','C965850':D+'LED-SMD_L1.6-W0.8-FD_YELLOW'}
LED={'C965852','C965853','C965850'}            # LCSC pad 1 = anode, KiCad pad 1 = cathode
FIX={'C318884':(0,0,0),                        # switch: symmetric, as on DUO
'C22373923':(270,-1.27,21.59),                 # 2x18 socket: symmetric, origin moved to centre
'C116740':(180,0,0),                           # tantalum: public JLC table, CP_EIA = 180. CHECK IN PREVIEW
'C160389':(0,0,0)}                             # JST SH: no outline available. CHECK IN PREVIEW
def loc(f):
    a=-math.radians(f.GetOrientationDegrees());o=collections.defaultdict(list)
    for p in f.Pads():
        v=p.GetPosition()-f.GetPosition();x,y=v.x/1e6,v.y/1e6
        if p.GetNumber():o[p.GetNumber()].append((x*math.cos(a)+y*math.sin(a),-x*math.sin(a)+y*math.cos(a)))
    return o
C={};lib='/home/sunil/Bruto/boards/quattro/libraries/Bruto_Quattro.pretty'
def fit(f,c):
    fp=str(f.GetFPID().GetLibItemName())
    if (c,fp) in C:return C[c,fp]
    if c in FIX:r=FIX[c]
    elif fp.startswith(('R_0402','C_0402','C_0805')):r=(0,0,0)
    else:
        K=loc(pcbnew.FootprintLoad(lib,fp));d,n=OUT[c].rsplit('/',1);E=loc(pcbnew.FootprintLoad(d,n))
        if c in LED:K={'1':K['2'],'2':K['1']}
        u=[k for k in K if len(K[k])==1 and len(E.get(k,[]))==1];R=[]
        for th in(0,90,180,270):
            t=math.radians(th);G=[(K[k][0][0]-E[k][0][0]*math.cos(t)-E[k][0][1]*math.sin(t),K[k][0][1]+E[k][0][0]*math.sin(t)-E[k][0][1]*math.cos(t)) for k in u]
            ox,oy=(sum(g[i] for g in G)/len(G) for i in(0,1));R.append((max(math.hypot(g[0]-ox,g[1]-oy) for g in G),th,ox,oy))
        R.sort();assert len(u)>1 and R[0][0]<.4 and R[1][0]>.6,(c,R);e,th,ox,oy=R[0]
        r=(th,ox if abs(ox)>.1 else 0,oy if abs(oy)>.1 else 0);print('  fit',c,fp[:34],'rot',th,'off %.2f %.2f'%r[1:],'err %.2f'%e)
    C[c,fp]=r;return r
def main():
    b=pcbnew.LoadBoard(sys.argv[1]);out=sys.argv[2];G={};P=[]
    for f in sorted(b.GetFootprints(),key=lambda f:(re.sub(r'\d','',f.GetReference()),int(re.sub(r'\D','',f.GetReference()) or 0))):
        c=f.GetField('LCSC').GetText() if f.HasField('LCSC') else ''
        if not c or f.IsDNP() or f.IsExcludedFromBOM():
            if not f.IsExcludedFromBOM():print('  LEFT OUT',f.GetReference())
            continue
        r=f.GetReference();th,ox,oy=fit(f,c);bot=f.IsFlipped();assert not bot or not(ox or oy)
        a=f.GetOrientationDegrees();o=math.radians(a);p=f.GetPosition();x=p.x/1e6+ox*math.cos(o)+oy*math.sin(o);y=p.y/1e6-ox*math.sin(o)+oy*math.cos(o)
        v=f.GetField('MPN').GetText() if r[0] in'JS' else f.GetValue()
        G.setdefault(c,[v,str(f.GetFPID().GetLibItemName()),[]])[2].append(r)
        P.append((r,'%.4fmm'%x,'%.4fmm'%-y,'Bottom' if bot else 'Top','%g'%(((180-a if bot else a)+th)%360)))
    with open(out+'/quattro_BOM_JLC.csv','w',newline='') as h:
        w=csv.writer(h);w.writerow(['Comment','Designator','Footprint','LCSC Part #','Quantity']);w.writerows([v,','.join(R),fp,c,len(R)] for c,(v,fp,R) in G.items())
    with open(out+'/quattro_CPL_JLC.csv','w',newline='') as h:
        w=csv.writer(h);w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation']);w.writerows(P)
    print('lines',len(G),'parts',len(P),'bottom',sum(p[3]=='Bottom' for p in P))
if __name__=='__main__':main()
