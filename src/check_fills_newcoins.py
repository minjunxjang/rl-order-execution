"""실제 주문을 가상 주문으로 바꿔 체결을 대조한다 (새 코인)"""

from paths import DATA, RESULTS, SRC

# July 2026: replace real resting orders by virtual ones and compare fills
import sys
from archive_newcoins import *
from environment import *
from newcoin_settings import use_x

CO = sys.argv[1]
use_x(CO)
L.priority(f8(float(sys.argv[3]) if len(sys.argv) > 3 else 0))
tot = [0] * 5
for day in [int(x) for x in sys.argv[2].split(",")]:
    K = load([day], coin=CO, leg=f"{DATA}/newcoins/spot/")
    f = np.load(f"{DATA}/newcoins/feat/{CO}_{day:02d}.npz")
    fo, ft = f["fo"], f["ft"]
    sF = np.argsort(fo, kind="stable")
    fs = fo[sF]
    for h in (3, 15):
        a = np.frombuffer(
            member(f"{CO.lower()}_orders_202607.tar", f"202607{day:02d}/{CO.lower()}_{h:02d}.data.xz"), DJ
        )
        ts = a["ts"].astype("i8")
        o = a[(a["st"] == 1) & (a["ot"] == 0) & (a["tif"] == 0)]
        ot = o["ts"].astype("i8")
        px = np.round(np.nan_to_num(dec(o["px"])) * TICKS[CO]).astype("i4")
        ask = o["ask"].astype("u1")
        i = np.searchsorted(K["bt"], ot, "left") - 1
        b = np.where(ask == 1, K["ba"][i], K["bb"][i])
        k = np.where(ask == 1, px <= b, px >= b) & (i > 0)
        o, ot, px, ask = o[k], ot[k], px[k], ask[k]
        T = a[~np.isin(a["st"], [1, 9])]
        s = np.argsort(T["oid"], kind="stable")
        T = T[s]
        j = np.minimum(np.searchsorted(T["oid"], o["oid"]), len(T) - 1)
        has = T["oid"][j] == o["oid"]
        end = np.where(has, T["ts"][j].astype("i8"), 0)
        j = np.minimum(np.searchsorted(fs, o["oid"]), len(fs) - 1)
        fil = fs[j] == o["oid"]
        tf = np.where(fil, ft[sF][j], 0)
        k = has & (end > ot)
        o, ot, px, ask, end, fil, tf = [x[k] for x in (o, ot, px, ask, end, fil, tf)]
        out = np.zeros(len(o), "i8")
        ot = ot.copy()
        lim = np.where(fil, tf + 60 * 10**9, end - 1).astype("i8")
        L.predict(l(len(o)), p(ask), p(px), p(ot), p(lim), p(out))
        early = (fil & (out > 0) & (out < tf)).sum()
        wrong = (~fil & (out > 0)).sum()
        d = (out - tf)[fil & (out > 0)] / 1e9
        print(
            CO,
            day,
            h,
            "orders",
            len(o),
            "filled",
            fil.sum(),
            "| earlier than real",
            early,
            "| filled but really cancelled",
            wrong,
            "| same block %.3f within 1s %.3f" % ((d == 0).mean(), (d <= 1).mean()),
            flush=True,
        )
        tot = [x + y for x, y in zip(tot, (len(o), fil.sum(), early, wrong, 0))]
print("total", tot[:4])
