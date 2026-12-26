# list members of a plain remote tar by range-reading headers
import requests,sys,json
def ls(f,limit=10**9):
    u=f'https://zenodo.org/api/records/18184441/files/{f}/content';s=requests.Session();off=0;out=[]
    while len(out)<limit:
        r=s.get(u,headers={'Range':f'bytes={off}-{off+1535}'},timeout=60);b=r.content
        if len(b)<512 or b[:512]==b'\0'*512: break
        h=b[:512];nm=h[:100].rstrip(b'\0').decode();sz=h[124:136].rstrip(b'\0 ');sz=int.from_bytes(h[124:136][1:],'big') if h[124]&0x80 else int(sz or b'0',8);tp=chr(h[156]);px=h[345:500].rstrip(b'\0').decode() if h[257:262]==b'ustar' else ''
        out.append((px+'/'+nm if px else nm,tp,off+512,sz));off+=512+(sz+511)//512*512
    return out
if __name__=='__main__':
    o=ls(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 10**9);json.dump(o,open(f'/root/d/ls_{sys.argv[1]}.json','w'));print(len(o),sum(x[3] for x in o)/1e9,'GB');[print(x) for x in o[:12]];[print(x) for x in o[-3:]]
