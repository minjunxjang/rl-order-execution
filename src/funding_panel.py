"""펀딩비, 선물 가격, 현물 가격을 읽는다"""

from paths import DATA, RESULTS, SRC
import json
import glob
import numpy as np
import pandas as pd

D = f"{DATA}/dec2025/raw/"


def panel(c):
    f = pd.DataFrame(json.load(open(D + f"funding_{c}.json")))
    f["h"] = pd.to_datetime(f.time, unit="ms", utc=True).dt.round("h")
    f["r"] = f.fundingRate.astype(float)
    f = f.drop_duplicates("h").set_index("h").r
    k = pd.DataFrame(json.load(open(D + f"candle_8h_{c}.json")))
    k["t"] = pd.to_datetime(k.t, unit="ms", utc=True)
    F = k.set_index("t").o.astype(float)
    x = []
    for p in sorted(glob.glob(D + f"{c}USDT-1h-*.csv")):
        d = pd.read_csv(p, header=None)
        if isinstance(d.iloc[0, 0], str):
            d = pd.read_csv(p)
            d.columns = range(d.shape[1])
        x.append(d)
    b = pd.concat(x)
    t = b[0].astype("i8").values
    t = np.where(t > 1e14, t // 1000, t)
    S = pd.Series(b[1].astype(float).values, index=pd.to_datetime(t, unit="ms", utc=True))
    S = S[~S.index.duplicated()]
    return f, F, S


if __name__ == "__main__":
    for c in ("BTC", "ETH", "SOL"):
        f, F, S = panel(c)
        print(
            c,
            "funding",
            f.index[0],
            f.index[-1],
            len(f),
            "missing h",
            len(pd.date_range(f.index[0], f.index[-1], freq="h")) - len(f),
            "| candle",
            F.index[0],
            F.index[-1],
            len(F),
            "| spot",
            S.index[0],
            S.index[-1],
            len(S),
        )
        for y in range(2023, 2027):
            g = f[f.index.year == y]
            print("  ", y, "funding ann %.1f%%" % (g.mean() * 8760 * 100), "share>0 %.2f" % (g > 0).mean())
        B = (F - S.reindex(F.index)) / S.reindex(F.index) * 1e4
        print("   basis bp by year", B.groupby(B.index.year).agg(["mean", "std"]).round(1).values.tolist())
