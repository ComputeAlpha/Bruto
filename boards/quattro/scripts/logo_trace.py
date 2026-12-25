# trace the logo PNG to outline rings (JSON): uv run --with contourpy --with pillow --with numpy scripts/logo_trace.py in.png out.json
import sys,json,numpy as np
from PIL import Image
from contourpy import contour_generator
im=Image.open(sys.argv[1]).convert('RGBA');bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im)
g=np.pad(np.asarray(bg.convert('L'),float),2,constant_values=255);lo,hi=g.min(),g.max()
def dp(p,e):
    if len(p)<3:return p
    a,b=p[0],p[-1];d=b-a;n=np.hypot(*d);q=p-a;D=np.hypot(*q.T) if n<1e-9 else abs(d[0]*q[:,1]-d[1]*q[:,0])/n;i=int(D.argmax())
    return np.vstack([dp(p[:i+1],e)[:-1],dp(p[i:],e)]) if D[i]>e else np.array([a,b])
R=[dp(l,.12)[:-1].tolist() for l in contour_generator(z=g).lines((lo+hi)/2) if len(l)>8]
json.dump(R,open(sys.argv[2],'w'));print(len(R),'rings',[len(r) for r in R])
