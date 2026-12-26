"""새 코인 결과와 검정"""

from paths import DATA, RESULTS, SRC

# five coins that were never used before
from stats_tools import *

O = f"{DATA}/analysis/"
CX = ("XRP", "NEAR", "WLD", "ZEC", "PUMP")
R = []
ST = []
C = {}
for d in (500, 900):
    M = {}
    for k in ("A", "B", "C", "R", "T", "mR", "mB"):
        q = []
        for c in CX:
            z = [np.load(f"{DATA}/newcoins/out/{c}_{b}.npz") for b in BK]
            dd = np.concatenate([x["day"] for x in z])
            v = np.concatenate([x[f"{k}{d}"] for x in z])
            q.append([v[dd == j].mean() for j in DAYS])
        M[k] = np.array(q).T
    n = sum(len(np.load(f"{DATA}/newcoins/out/{c}_{b}.npz")["s"]) for c in CX for b in BK)
    for k in "ABC":
        X = M[k] - M["R"]
        ST.append(
            dict(
                family="New coins",
                latency_ms=d,
                comparison=f"{NAME[k]} - RL",
                unit="bp per round trip",
                sample="day (5-coin mean)",
                **tests(X.mean(1)),
            )
        )
        for i, c in enumerate(CX):
            t = tests(X[:, i])
            R.append(dict(latency_ms=d, coin=c, comparison=f"{NAME[k]} - RL", **t))
    C[d] = {
        **{NAME.get(k, k): M[k].mean(0).round(3).tolist() + [round(float(M[k].mean()), 3)] for k in "ABCRT"},
        "taker RL %": ((1 - M["mR"] / 2) * 100).mean(0).round(1).tolist(),
    }
    t = tests((M["B"] - M["T"]).mean(1))
    C[d]["Limit - SOL rule"] = (round(t["mean"], 3), round(t["t"], 1))
    t = tests((M["C"] - M["T"]).mean(1))
    C[d]["Rule - SOL rule"] = (round(t["mean"], 3), round(t["t"], 1))
    print(d, "round trips started", n, C[d])
ST = pd.DataFrame(ST)
ST["p_holm"] = holm(ST.p)
R = pd.DataFrame(R)
ST.to_csv(O + "st_new.csv", index=False)
R.to_csv(O + "new_coin.csv", index=False)
json.dump({str(k): v for k, v in C.items()}, open(O + "new_raw.json", "w"))
print(ST[["latency_ms", "comparison", "mean", "lo", "hi", "t", "p", "p_holm", "p_boot", "share_pos"]].to_string())
print(
    R[["latency_ms", "coin", "comparison", "mean", "t", "share_pos"]]
    .pivot(index=["latency_ms", "coin"], columns="comparison", values=["mean", "t", "share_pos"])
    .round(2)
    .to_string()
)
