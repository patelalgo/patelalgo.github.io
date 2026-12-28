# Downloads Shark Exchange 1-minute perpetual candles (public data, no key) into d/shark.
# Finished months are one file each. Days of the running month are one file each until the month ends.
# File: gzip of varints per minute: zigzag(open-prevClose), zigzag(close-open), high-max(o,c), min(o,c)-low, in price ticks.
import gzip,json,os,sys,time,urllib.request as U,urllib.error
from datetime import datetime,timedelta,timezone as Z
C={"BTC":("BTCUSDT",10,"2024-01-01"),"ETH":("ETHUSDT",100,"2024-01-01"),"XAUT":("XAUTUSDT",100,"2026-06-01")}
R="d/shark/";DAY=86400;D=lambda s:int(datetime.strptime(s,"%Y-%m-%d").replace(tzinfo=Z.utc).timestamp());S=lambda t:datetime.fromtimestamp(t,Z.utc).strftime("%Y-%m-%d")
last=[0]
def ask(pair,a,b,ty="LAST_PRICE"):
    for i in range(8):
        time.sleep(max(0,last[0]+1.05-time.time()));last[0]=time.time()
        q=U.Request("https://api.sharkexchange.in/v1/market/klines?priceType="+ty,data=json.dumps(dict(pair=pair,interval="1m",startTime=a*1000,endTime=b*1000-1,limit=1500)).encode(),headers={"content-type":"application/json","user-agent":"patelalgo"})
        try:
            with U.urlopen(q,timeout=40) as f:return json.load(f)
        except (OSError,ValueError) as e:
            print("retry",pair,S(a),e,flush=True);time.sleep(min(90,5*2**i))
    raise SystemExit("Shark did not answer")
def full(pair,a,ty):
    # Shark repeats some candles and keeps only the last 1500 rows, so the start of a day may need another request
    X={};b=a+DAY
    while 1:
        x=ask(pair,a,b,ty)
        for r in x:
            t=int(r["startTime"])//1000
            if a<=t<b:X[t]=[float(r[k]) for k in("open","high","low","close")]
        if len(x)<1500 or not X or min(X)<=a or min(X)>=b:return X
        b=min(X)
def day(pair,a):
    # minutes without a last price use Shark's mark price, which exists from January 2026
    X=full(pair,a,"LAST_PRICE")
    if len(X)<1440:
        for t,v in full(pair,a,"MARK_PRICE").items():X.setdefault(t,v)
    return X
def enc(rows):
    o=bytearray();p=0
    def v(n):
        while n>127:o.append(n&127|128);n>>=7
        o.append(n)
    z=lambda n:2*n if n>=0 else -2*n-1
    for a,h,l,c in rows:v(z(a-p));v(z(c-a));v(h-max(a,c));v(min(a,c)-l);p=c
    return gzip.compress(bytes(o),9,mtime=0)
def dec(b):
    b=gzip.decompress(b);i=0;R=[];p=0
    def v():
        nonlocal i
        n=s=0
        while 1:
            x=b[i];i+=1;n|=(x&127)<<s;s+=7
            if x<128:return n
    u=lambda n:n//2 if n%2==0 else -(n+1)//2
    while i<len(b):a=p+u(v());c=a+u(v());h=max(a,c)+v();l=min(a,c)-v();R.append((a,h,l,c));p=c
    return R
def rows(pair,m,a,prev):
    x=day(pair,a);T=[];g=0
    if not x or len(x)<1440 and a>=time.time()//DAY*DAY-3*DAY:return None,len(x)
    for t in range(a,a+DAY,60):
        r=x.get(t)
        if r:r=tuple(round(q*m) for q in r);r=(r[0],max(r),min(r),r[3])
        else:
            g+=1;c=prev if prev is not None else round(x[min(x)][0]*m);r=(c,)*4
        T.append(r);prev=r[3]
    return T,g
def main():
    os.makedirs(R,exist_ok=True);ix=json.load(open(R+"index.json")) if os.path.exists(R+"index.json") else {};today=int(time.time())//DAY*DAY;ch=0
    for u,(pair,m,first) in C.items():
        P=R+u+"/";os.makedirs(P,exist_ok=True);t=ix.get(u,{"m":m,"a":D(first),"b":D(first)});buf=[];prev=None
        while t["b"]<today:
            a=t["b"];full=S(a)[:7]!=S(today-1)[:7] or S(today)[8:]=="01"
            if a+DAY>today-600+DAY:break
            r,g=rows(pair,m,a,prev)
            if r is None:print("incomplete day",u,S(a),g);break
            if g:print("gaps",u,S(a),g,flush=True)
            open(P+S(a)+".bin","wb").write(enc(r));prev=r[-1][3];t["b"]=a+DAY;ch+=1
            if S(a+DAY)[8:]=="01":
                mo=S(a)[:7];F=sorted(f for f in os.listdir(P) if f.startswith(mo+"-"));open(P+mo+".bin","wb").write(enc([q for f in F for q in dec(open(P+f,"rb").read())]));[os.remove(P+f) for f in F]
            ix[u]=t;json.dump(ix,open(R+"index.json","w"))
        ix[u]=t;print(u,S(t["a"]),"to",S(t["b"]-60),flush=True)
    json.dump(ix,open(R+"index.json","w"));print("days added",ch)
main()
