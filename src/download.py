"""Zenodo 파일을 조각으로 나눠 받는다. 끊기면 이어서 받는다. 인자: dec2025|jul2026|newcoins 파일이름 [연결 수]"""

# resumable segmented download of one Zenodo file
import requests
import sys
import os
import threading
import queue
import time
from paths import DATA

RECORD = dict(dec2025="18184441", jul2026="24563234", newcoins="24563234")
month, f, nc = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4
U = f"https://zenodo.org/api/records/{RECORD[month]}/files/{f}/content"
P = f"{DATA}/{month}/z/{f}"
os.makedirs(os.path.dirname(P), exist_ok=True)
S = int(requests.head(U, allow_redirects=True, timeout=60).headers["content-length"])
G = 32 << 20
N = (S + G - 1) // G
if not os.path.exists(P):
    open(P, "wb").truncate(S)
done = set(map(int, open(P + ".ok").read().split())) if os.path.exists(P + ".ok") else set()
q = queue.Queue()
[q.put(i) for i in range(N) if i not in done]
L = threading.Lock()
t0 = time.time()
k = [0]


def w():
    s = requests.Session()
    while True:
        try:
            i = q.get_nowait()
        except queue.Empty:
            return
        a = i * G
        b = min(S, a + G) - 1
        for t in range(12):
            try:
                r = s.get(U, headers={"Range": f"bytes={a}-{b}"}, timeout=(30, 60), stream=True)
                if r.status_code != 206:
                    raise IOError(r.status_code)
                p = a
                with open(P, "r+b") as h:
                    h.seek(a)
                    for c in r.iter_content(1 << 20):
                        h.write(c)
                        p += len(c)
                if p != b + 1:
                    raise IOError("short")
                with L:
                    open(P + ".ok", "a").write(f"{i}\n")
                    k[0] += b - a + 1
                    print(
                        i, len(done) + k[0] // G, "/", N, round(k[0] / 1e6 / (time.time() - t0), 2), "MB/s", flush=True
                    )
                break
            except Exception as e:
                print("retry", i, e, flush=True)
                time.sleep(5 * (t + 1))


T = [threading.Thread(target=w) for _ in range(nc)]
[t.start() for t in T]
[t.join() for t in T]
print("DONE", flush=True)
