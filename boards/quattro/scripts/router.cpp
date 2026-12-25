// Negotiated-congestion (PathFinder) grid router: F.Cu / In2 / B.Cu, solid GND on In1.
// router in.txt out.txt iters seed in2cost viacost presgrow
#include <bits/stdc++.h>
using namespace std; typedef unsigned u32;
#ifdef FINE
const double G=.05,GAP=.1;double HW=.05,CL=.105;
#else
const double G=.0625,GAP=.12;double HW=.0635,CL=.125;
#endif
 const int L=3; int W,H;float HI=.25f;double PI2=4; double VR=.225;
struct P{double x,y;}; struct It{int net,cl;char k;int mask;string ref;vector<P>q;};
struct Cl{bool sat,pads;vector<u32>cells;}; struct Net{string name,cls;int plane=0;vector<Cl>c;vector<u32>path;vector<int>vias;vector<vector<u32>>segs;int fails=0;vector<string>failref;vector<string>cref;double prio=0;};
vector<It> its; vector<P> edge,vfz; map<int,Net> nets;
static bool inside(const vector<P>&q,double x,double y){bool r=false;for(size_t i=0,j=q.size()-1;i<q.size();j=i++)if((q[i].y>y)!=(q[j].y>y)&&x<(q[j].x-q[i].x)*(y-q[i].y)/(q[j].y-q[i].y)+q[i].x)r=!r;return r;}
static double dist(const vector<P>&q,double x,double y){double m=1e9;for(size_t i=0,j=q.size()-1;i<q.size();j=i++){double dx=q[i].x-q[j].x,dy=q[i].y-q[j].y,l=dx*dx+dy*dy,t=l?((x-q[j].x)*dx+(y-q[j].y)*dy)/l:0;t=max(0.,min(1.,t));m=min(m,hypot(x-q[j].x-t*dx,y-q[j].y-t*dy));}return m;}
vector<short> own,ownV; vector<unsigned char> occ,occV,inVF; vector<float> hist,histV;
inline u32 id(int l,int x,int y){return (u32)(l*(long)H+y)*W+x;}
template<class F>void rast(const vector<P>&q,double r,F f){double x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;for(auto&p:q){x0=min(x0,p.x);x1=max(x1,p.x);y0=min(y0,p.y);y1=max(y1,p.y);}
 for(int y=max(0,(int)floor((y0-r)/G));y<=min(H-1,(int)ceil((y1+r)/G));y++)for(int x=max(0,(int)floor((x0-r)/G));x<=min(W-1,(int)ceil((x1+r)/G));x++){double X=x*G,Y=y*G;bool in=inside(q,X,Y);double d=in?0:dist(q,X,Y);if(d<r||in)f(x,y,in,in?dist(q,X,Y):0);}}
void setown(short&o,int n){if(o==0)o=n;else if(o!=n)o=-1;}
struct D{int dx,dy;};vector<D> dTT,dTV,dVV;
vector<u32> att;u32 attk=0,attn=0;bool noin2=false;vector<u32> mark;u32 mk=0;vector<u32> markV;
template<class F>void stamps(const vector<u32>&path,const vector<int>&vias,F fT,F fV){mk++;long A=(long)W*H;
 auto sT=[&](int l,int x,int y,const vector<D>&d){for(auto&q:d){int X=x+q.dx,Y=y+q.dy;if(X<0||Y<0||X>=W||Y>=H)continue;u32 c=id(l,X,Y);if(mark[c]!=mk){mark[c]=mk;fT(c);}}};
 auto sV=[&](int x,int y,const vector<D>&d){for(auto&q:d){int X=x+q.dx,Y=y+q.dy;if(X<0||Y<0||X>=W||Y>=H)continue;u32 c=Y*W+X;if(markV[c]!=mk){markV[c]=mk;fV(c);}}};
 for(u32 c:path){int l=c/A;u32 r=c%A;sT(l,r%W,r/W,dTT);sV(r%W,r/W,dTV);}
 for(int v:vias){for(int l=0;l<L;l++)sT(l,v%W,v/W,dTV);sV(v%W,v/W,dVV);}}
void add(Net&n,int s){stamps(n.path,n.vias,function<void(u32)>([&](u32 c){occ[c]+=s;}),function<void(u32)>([&](u32 c){occV[c]+=s;}));}
vector<float> g;vector<unsigned char> par;vector<u32> ver,goal;u32 vv=0;double pres=.5,in2c=1.7,viac=14;
const int DX[8]={1,1,0,-1,-1,-1,0,1},DY[8]={0,1,1,1,0,-1,-1,-1};
struct Q{float f;u32 c;bool operator<(const Q&o)const{return f>o.f;}};
mt19937 rng;
void route(int ni,Net&n){long A=(long)W*H;static const double CF=getenv("CRIT")?atof(getenv("CRIT")):1,CV=getenv("CRITV")?atof(getenv("CRITV")):1;bool cr=n.cls=="USB"||n.cls=="CLK"||n.cls=="RING"||n.cls=="QSPI";
 struct RS{double a,b;~RS(){pres=a;viac=b;}}rs{pres,viac};if(cr){pres*=CF;viac*=CV;}
 noin2=getenv("NOIN2")&&(n.cls=="USB"||n.cls=="CLK");att.clear();
 {static map<string,int> nm;if(nm.empty())for(auto&[i,m]:nets)nm[m.name]=i;string p=n.name;size_t z=p.size();if(n.cls=="USB"&&z>2&&(p.substr(z-2)=="DM"||p.substr(z-2)=="DP")){p[z-1]=p[z-1]=='M'?'P':'M';if(nm.count(p)&&!nets[nm[p]].path.empty()){att.assign(A*L,0);attk=1;for(u32 c:nets[nm[p]].path){int l=c/A;u32 r=c%A;int x=r%W,y=r/W;for(int dy=-6;dy<=6;dy++)for(int dx=-6;dx<=6;dx++){int X=x+dx,Y=y+dy;if(X>=0&&Y>=0&&X<W&&Y<H)att[id(l,X,Y)]=1;}}}}}
n.path.clear();n.vias.clear();n.segs.clear();n.fails=0;n.failref.clear();
 vector<int> todo;vector<vector<u32>> comp;vector<bool> sat;for(auto&c:n.c){comp.push_back(c.cells);sat.push_back(c.sat);}
 static vector<int> cellc;if(cellc.empty())cellc.assign((size_t)A*L,-1);
 vector<int> uf(comp.size());iota(uf.begin(),uf.end(),0);function<int(int)> fd=[&](int a){return uf[a]==a?a:uf[a]=fd(uf[a]);};
 for(size_t i=0;i<comp.size();i++)for(u32 c:comp[i])cellc[c]=i;
 vector<u32> touched;set<int> myv;
 vector<int> ord;for(size_t i=0;i<comp.size();i++)ord.push_back(i);
 shuffle(ord.begin(),ord.end(),rng);
 auto tryone=[&](int s0)->bool{int s=fd(s0);
  // goal: any cell in another component (sat component for plane nets), or a new plane via
  vv++;priority_queue<Q> pq;vector<u32> src;int bx0=1e9,bx1=-1,by0=1e9,by1=-1;
  for(size_t i=0;i<comp.size();i++){if(fd(i)==s){for(u32 c:comp[i]){if(ver[c]!=vv){ver[c]=vv;g[c]=0;par[c]=255;src.push_back(c);}}}
   else if(!n.plane||sat[fd(i)])for(u32 c:comp[i]){u32 r=c%A;int x=r%W,y=r/W;bx0=min(bx0,x);bx1=max(bx1,x);by0=min(by0,y);by1=max(by1,y);}}
  bool pv=n.plane>0;if(!pv&&bx1<0)return false;
  if(n.plane==3){double a=1e9,b=-1e9,c=1e9,d=-1e9;for(auto&p:vfz){a=min(a,p.x);b=max(b,p.x);c=min(c,p.y);d=max(d,p.y);}bx0=min(bx0,(int)(a/G));bx1=max(bx1,(int)(24/G));by0=0;by1=H;}
  auto h=[&](int x,int y)->float{if(n.plane==1||n.plane==2)return 0;int dx=max(0,max(bx0-x,x-bx1)),dy=max(0,max(by0-y,y-by1));return (max(dx,dy)+.414f*min(dx,dy));};
  for(u32 c:src){u32 r=c%A;pq.push({h(r%W,r/W),c});}
  u32 end=UINT_MAX;bool endvia=false;static vector<unsigned char> closed;static vector<u32> cver;if(cver.empty())cver.assign(A*L,0);
  while(!pq.empty()){Q q=pq.top();pq.pop();u32 c=q.c;if(cver[c]==vv)continue;cver[c]=vv;int l=c/A;u32 r=c%A;int x=r%W,y=r/W;
   if(c==UINT_MAX)break;
   int cc=cellc[c];if(cc>=0&&fd(cc)!=s&&(!n.plane||sat[fd(cc)])){end=c;break;}
   if(par[c]==20){end=c;endvia=true;break;}
   float gc=g[c];int pd=par[c];
   for(int d=0;d<8;d++){int X=x+DX[d],Y=y+DY[d];if(X<0||Y<0||X>=W||Y>=H)continue;u32 e=id(l,X,Y);short o=own[e];if(o!=0&&o!=ni)continue;if(cver[e]==vv)continue;
    float st=(d&1)?1.41421f:1.f;if(!att.empty()&&att[e]!=attk)st*=1.6f;if(l==1&&noin2)st*=4;float bend=0;if(pd<8){int dd=abs(pd-d);dd=min(dd,8-dd);bend=dd==0?0:dd==1?.35f:dd==2?3.f:30.f;}
    float ng=gc+bend+st*(l==1?in2c:1.f)*(1+hist[e])*(1+pres*occ[e]);
    if(ver[e]!=vv||ng<g[e]-1e-4f){ver[e]=vv;g[e]=ng;par[e]=d;pq.push({ng+h(X,Y),e});}}
   short ov=ownV[r];if((ov==0||ov==ni)&&pd<8+0||((ov==0||ov==ni)&&(pd==255||pd>=10)&&pd<20)){
    bool ok=true;if(!myv.count(r))for(int v:myv){int ddx=v%W-x,ddy=v/W-y;if(hypot(ddx,ddy)*G<.5){ok=false;break;}}
    if(ok){float vc=viac*(1+histV[r])*(1+pres*occV[r]);
     bool plhit=pv&&(n.plane==1||(n.plane==2&&inVF[r]==0)||(n.plane==3&&inVF[r]==2));
     if(plhit){ // virtual finishing node: use layer that is not l as marker
      float ng=gc+vc;u32 e=id((l+1)%3,x,y);if(cver[e]!=vv&&(ver[e]!=vv||ng<g[e])){ver[e]=vv;g[e]=ng;par[e]=20;pq.push({ng,e});static vector<unsigned char> dummy;}
      if(cver[e]==vv){end=c;endvia=true;par[c]=pd;goto done;}}
     else for(int k=0;k<L;k++)if(k!=l){u32 e=id(k,x,y);short o=own[e];if(o!=0&&o!=ni)continue;if(cver[e]==vv)continue;if((n.plane==1||n.plane==2)&&k==1)continue;float ng=gc+vc;if(ver[e]!=vv||ng<g[e]-1e-4f){ver[e]=vv;g[e]=ng;par[e]=10+l;pq.push({ng+h(x,y),e});}}}}
  }
  done:
  if(end==UINT_MAX)return false;
  vector<u32> pth;u32 c=end;int newc=comp.size();
  if(endvia&&par[c]==20){u32 r=c%A;int l=c/A,pl=(l+2)%3;n.vias.push_back(r);myv.insert(r);pth.push_back(c);for(int k=0;k<L;k++)pth.push_back(id(k,r%W,r/W));c=id(pl,r%W,r/W);}
  else if(endvia){u32 r=c%A;if(!myv.count(r))n.vias.push_back(r);myv.insert(r);for(int k=0;k<L;k++)pth.push_back(id(k,r%W,r/W));}
  vector<u32> seg;int hit=-1;if(cellc[end]>=0&&!endvia)hit=fd(cellc[end]);
  while(true){seg.push_back(c);pth.push_back(c);int p=par[c];if(p==255)break;u32 r=c%A;int l=c/A,x=r%W,y=r/W;
   if(p>=10&&p<13){n.segs.push_back(seg);seg.clear();if(!myv.count(r)){n.vias.push_back(r);myv.insert(r);}for(int k=0;k<L;k++)pth.push_back(id(k,x,y));c=id(p-10,x,y);}
   else c=id(l,x-DX[p],y-DY[p]);}
  n.segs.push_back(seg);comp.push_back(pth);sat.push_back(endvia);uf.push_back(newc);
  for(u32 e:pth){if(cellc[e]<0){cellc[e]=newc;touched.push_back(e);}}
  int rs=fd(s);bool sv=sat[rs]||endvia||(hit>=0&&sat[hit]);uf[newc]=newc;uf[rs]=newc;if(hit>=0)uf[hit]=newc;sat[newc]=sv;return true;};
 if(n.plane){for(int i:ord)if(!sat[fd(i)]&&n.c[i].pads&&!n.c[i].cells.empty()){if(!tryone(i)){n.fails++;n.failref.push_back(n.cref[i]);}}else if(n.c[i].cells.empty()&&!sat[i]&&n.c[i].pads){n.fails++;n.failref.push_back(n.cref[i]);}}
 else{int guard=0;set<int> dead;while(guard++<200){set<int> r;for(int i:ord)if(n.c[i].pads)r.insert(fd(i));if(r.size()<2)break;int s=-1;size_t best=1e9;for(int i:ord)if(n.c[i].pads&&!dead.count(fd(i))&&comp[fd(i)].size()<best){best=comp[fd(i)].size();s=i;}
   if(s<0){n.fails+=r.size()-1;break;}if(!tryone(s)){dead.insert(fd(s));n.failref.push_back(n.cref[s]);}}}
 for(auto&c:comp)for(u32 e:c)cellc[e]=-1;
 set<u32> u;for(auto&s:n.segs)for(u32 c:s)u.insert(c);n.path.assign(u.begin(),u.end());}
int main(int c,char**v){ifstream f(v[1]);string t;int iters=atoi(v[3]);rng.seed(atoi(v[4]));in2c=atof(v[5]);viac=atof(v[6]);double grow=atof(v[7]);if(c>8)HI=atof(v[8]);if(c>10)PI2=atof(v[10]);double pmax=c>9?atof(v[9]):60;
 auto rp=[&](vector<P>&q){int k;f>>k;q.resize(k);for(auto&p:q)f>>p.x>>p.y;};
 while(f>>t){if(t=="EDGE")rp(edge);else if(t=="VFZ")rp(vfz);else if(t=="NET"){int i;f>>i;Net&n=nets[i];f>>n.name>>n.plane>>n.cls;}else if(t=="CL"){int i,k,s,p;f>>i>>k>>s>>p;Net&n=nets[i];if((int)n.c.size()<=k){n.c.resize(k+1);n.cref.resize(k+1);}n.c[k].sat=s;n.c[k].pads=p;}else if(t=="IT"){It i;f>>i.net>>i.cl>>i.k>>i.mask>>i.ref;rp(i.q);its.push_back(i);}}
 W=(int)(102/G);H=(int)(53.5/G);size_t A=(size_t)W*H;own.assign(A*L,0);ownV.assign(A,0);occ.assign(A*L,0);occV.assign(A,0);hist.assign(A*L,0);histV.assign(A,0);inVF.assign(A,0);mark.assign(A*L,0);markV.assign(A,0);g.resize(A*L);par.resize(A*L);ver.assign(A*L,0);
 auto disk=[&](double r,vector<D>&d){int k=ceil(r/G);for(int y=-k;y<=k;y++)for(int x=-k;x<=k;x++)if(hypot(x,y)*G<r-1e-9)d.push_back({x,y});};
 disk(2*HW+GAP+.0005,dTT);disk(HW+VR+GAP+.0005,dTV);disk(2*VR+GAP+.0005,dVV);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){double X=x*G,Y=y*G;bool in=inside(edge,X,Y);double d=in?dist(edge,X,Y):0;if(!in||d<.3+HW)for(int l=0;l<L;l++)own[id(l,x,y)]=-1;if(!in||d<.3+VR)ownV[y*W+x]=-1;
  bool z=inside(vfz,X,Y);double e=dist(vfz,X,Y);inVF[y*W+x]=z?(e>.3?2:1):(e>.5?0:1);}
 for(auto&i:its){int nn=i.net?i.net:-1;double ex=i.k=='H'?.1:0;
  for(int l=0;l<L;l++)if(i.mask>>l&1)rast(i.q,HW+CL+ex,[&](int x,int y,bool,double){setown(own[id(l,x,y)],nn);});
  if(!(i.k=='Z'&&i.mask==2))rast(i.q,VR+CL+ex,[&](int x,int y,bool,double){setown(ownV[y*W+x],nn);});
  if(i.k=='S')rast(i.q,VR+.03,[&](int x,int y,bool,double){ownV[y*W+x]=-1;});
  if(i.k=='P'||i.k=='V'||i.k=='H')rast(i.q,.22,[&](int x,int y,bool,double){ownV[y*W+x]=-1;});}
 for(auto&i:its)if(i.net&&i.k!='H'){Cl&k=nets[i.net].c[i.cl];if(i.k=='S'||i.k=='P')nets[i.net].cref[i.cl]=i.ref;for(int l=0;l<L;l++)if(i.mask>>l&1)rast(i.q,0,[&](int x,int y,bool in,double d){if(in&&(d>.03||i.k=='T'))if(own[id(l,x,y)]==i.net&&!(i.k=='Z'&&l==1))k.cells.push_back(id(l,x,y));});}
 vector<int> ord;int need=0;for(auto&[i,n]:nets){int pc=0;double x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;for(auto&k:n.c)if(k.pads){pc++;for(u32 e:k.cells){u32 r=e%A;double x=r%W,y=r/W;x0=min(x0,x);x1=max(x1,x);y0=min(y0,y);y1=max(y1,y);}}
  if(pc<2)continue;need++;n.prio=(x1-x0)+(y1-y0);if(n.plane)n.prio=n.plane==3?500:-1;if(n.cls=="CLK")n.prio=1;if(n.cls=="USB")n.prio=2;if(n.cls=="QSPI")n.prio=3;if(n.cls=="RING")n.prio=4;ord.push_back(i);
  for(size_t k=0;k<n.c.size();k++)if(n.c[k].pads&&n.c[k].cells.empty())fprintf(stderr,"no access %s %s\n",n.name.c_str(),n.cref[k].c_str());}
 if(getenv("ONLY")){string o=string(",")+getenv("ONLY")+",";vector<int> k;for(int i:ord)if(o.find(","+nets[i].cls+",")!=string::npos)k.push_back(i);ord=k;}
 sort(ord.begin(),ord.end(),[&](int a,int b){return nets[a].prio<nets[b].prio;});fprintf(stderr,"nets to route %d\n",need);
 auto T0=chrono::steady_clock::now();double bestv=1e18;
 auto conf=[&](Net&n){int k=0;for(u32 e:n.path)if(occ[e]>1)k++;for(int e:n.vias)if(occV[e]>1)k+=3;return k;};
 auto dump=[&](){string tmp=string(v[2])+".part";{ofstream o(tmp);for(int i:ord){Net&n=nets[i];o<<"NET "<<n.name<<" "<<conf(n)<<" "<<n.fails;for(auto&r:n.failref)o<<" "<<r;o<<"\n";for(int e:n.vias)o<<"V "<<e%W*G<<" "<<e/W*G<<"\n";for(auto&s:n.segs){if(s.size()<2)continue;vector<u32> k{s[0]};for(size_t j=1;j+1<s.size();j++)if((int)(s[j]-s[j-1])!=(int)(s[j+1]-s[j]))k.push_back(s[j]);k.push_back(s.back());o<<"T "<<s[0]/A<<" "<<k.size();for(u32 e:k)o<<" "<<e%A%W*G<<" "<<e%A/W*G;o<<"\n";}}}rename(tmp.c_str(),v[2]);};
 vector<int> cur=ord;bool warm=false;const char*HOLD=getenv("HOLD");
 if(c>11){warm=true;pres=getenv("PRES0")?atof(getenv("PRES0")):pmax;ifstream w(v[11]);string ln;map<string,int> nm;for(auto&[i,n]:nets)nm[n.name]=i;Net*n=0;auto C=[&](int l,double x,double y){return id(l,(int)lround(x/G),(int)lround(y/G));};
  while(getline(w,ln)){istringstream q(ln);string k;q>>k;if(k=="NET"){string nn;q>>nn;n=nm.count(nn)&&!(getenv("SKIP")&&nn==getenv("SKIP"))?&nets[nm[nn]]:0;}else if(!n)continue;else if(k=="V"){double x,y;q>>x>>y;n->vias.push_back(C(0,x,y));for(int l=0;l<L;l++)n->path.push_back(C(l,x,y));}
   else if(k=="T"){int l,m;q>>l>>m;vector<u32> sg;double x,y,px=0,py=0;for(int j=0;j<m;j++){q>>x>>y;if(j){int s=max(lround(fabs(x-px)/G),lround(fabs(y-py)/G));for(int t=1;t<=s;t++)sg.push_back(C(l,px+(x-px)*t/s,py+(y-py)*t/s));}else sg.push_back(C(l,x,y));px=x;py=y;}n->segs.push_back(sg);n->path.insert(n->path.end(),sg.begin(),sg.end());}}
  int drop=0;for(int i:ord){Net&n=nets[i];bool ok=true;for(u32 e:n.path)if(own[e]!=0&&own[e]!=i)ok=false;for(int e:n.vias)if(ownV[e]!=0&&ownV[e]!=i)ok=false;if(!ok){n.path.clear();n.vias.clear();n.segs.clear();drop++;}}fprintf(stderr,"dropped %d\n",drop);
  for(int i:ord){Net&n=nets[i];sort(n.path.begin(),n.path.end());n.path.erase(unique(n.path.begin(),n.path.end()),n.path.end());add(n,1);}cur.clear();for(int i:ord)if(nets[i].segs.empty()||getenv("ALL"))cur.push_back(i);}
 for(int it=1;it<=iters;it++){for(int i:cur){Net&n=nets[i];if(HOLD&&n.name==HOLD&&it>1&&it%30)continue;if(it>1||warm)add(n,-1);route(i,n);add(n,1);}
  int bad=0,cells=0,fails=0;vector<int> nx;for(int i:ord){Net&n=nets[i];int k=conf(n);fails+=n.fails;if(k||n.fails){nx.push_back(i);}if(k){bad++;cells+=k;}}
  for(int i:ord){Net&n=nets[i];for(u32 e:n.path)if(occ[e]>1)hist[e]+=HI*(occ[e]-1);for(int e:n.vias)if(occV[e]>1)histV[e]+=1.4f*HI*(occV[e]-1);}
  double s=chrono::duration<double>(chrono::steady_clock::now()-T0).count();double val=fails*1000.+bad*20+cells*.1;if(it%5==0||it<4||!bad)fprintf(stderr,"it %d t %.0f conflicted %d cells %d fails %d pres %.2f\n",it,s,bad,cells,fails,pres);
  if(val<bestv){bestv=val;dump();}
  if(!bad&&!fails&&PI2<=0){dump();fprintf(stderr,"SOLVED\n");return 0;}
  if(!bad&&!fails){ // polish: conflict-free already, now shorten and leave the 3V3 plane; a net can always keep its old path
   fill(hist.begin(),hist.end(),0.f);fill(histV.begin(),histV.end(),0.f);pres=1e4;double t0=in2c;in2c=PI2;viac=9;
   auto len=[&](){double q[3]={0,0,0};size_t vn=0;for(int i:ord){vn+=nets[i].vias.size();for(u32 e:nets[i].path)q[e/A]+=G;}fprintf(stderr,"len F %.0f In2 %.0f B %.0f vias %zu\n",q[0],q[1],q[2],vn);};len();
   for(int k=0;k<8;k++){if(k%2)shuffle(ord.begin(),ord.end(),rng);else sort(ord.begin(),ord.end(),[&](int a,int b){return nets[a].prio<nets[b].prio;});
    for(int i:ord){Net&n=nets[i];auto sp=n.path;auto sv=n.vias;auto ss=n.segs;add(n,-1);route(i,n);add(n,1);if(conf(n)||n.fails){add(n,-1);n.path=sp;n.vias=sv;n.segs=ss;n.fails=0;n.failref.clear();add(n,1);}}
    len();dump();}
   fprintf(stderr,"SOLVED\n");return 0;}
  pres=min(pres*grow,pmax);cur=nx;
  if(it%12==0){cur=ord;}}
 fprintf(stderr,"best %.1f\n",bestv);}
