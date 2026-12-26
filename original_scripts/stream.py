# fetch one Zenodo tar.xz in parallel pieces and unpack it on the fly (nothing but the unpacked files touches the disk)
import requests,sys,subprocess,hashlib,time
from concurrent.futures import ThreadPoolExecutor
f,out,nc=sys.argv[1],sys.argv[2],int(sys.argv[3]);U=f'https://zenodo.org/api/records/18184441/files/{f}/content';S=int(requests.head(U,allow_redirects=True,timeout=60).headers['content-length']);G=32<<20;N=(S+G-1)//G
def get(i):
    a=i*G;b=min(S,a+G)-1
    for t in range(15):
        try:
            r=requests.get(U,headers={'Range':f'bytes={a}-{b}'},timeout=(30,90))
            if r.status_code==206 and len(r.content)==b-a+1: return r.content
        except Exception as e: pass
        time.sleep(4*(t+1))
    raise IOError(i)
p=subprocess.Popen(['tar','xJf','-','-C',out],stdin=subprocess.PIPE);h=hashlib.md5();t0=time.time()
with ThreadPoolExecutor(nc) as ex:
    q=[];n=0
    for i in range(min(nc*2,N)): q.append(ex.submit(get,i));n+=1
    k=0
    while q:
        b=q.pop(0).result();h.update(b);p.stdin.write(b);k+=1
        if n<N: q.append(ex.submit(get,n));n+=1
        if k%20==0: print(k,'/',N,round(k*G/1e6/(time.time()-t0),1),'MB/s',flush=True)
p.stdin.close();print('tar exit',p.wait(),'md5',h.hexdigest(),'DONE',flush=True)
