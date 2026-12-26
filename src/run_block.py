"""한 구간을 학습하고 평가한다. 인자: 코인 달 학습시작 학습끝 시험시작 시험끝 지연 시드 이름"""

import sys
import walk_forward as roll
import numpy as np

co, mon, tr0, tr1, te0, te1, dl, sd, tag = sys.argv[1:10]
o, r = roll.block(
    co,
    mon,
    list(range(int(tr0), int(tr1) + 1)),
    list(range(int(te0), int(te1) + 1)),
    delays=tuple(float(x) for x in dl.split(",")),
    seeds=tuple(int(x) for x in sd.split(",")),
    tag=tag,
)
if mon == "dec" or tag == "check":
    for d in dl.split(","):
        d = str(int(float(d)))
        print(
            co,
            tag,
            f"train {tr0}-{tr1} test {te0}-{te1} delay {d} rule {r[float(d)][1:]}",
            "A %.2f B %.2f C %.2f R %.2f" % tuple(o[m + d].mean() for m in "ABCR"),
            "B-R %.3f C-R %.3f" % ((o["B" + d] - o["R" + d]).mean(), (o["C" + d] - o["R" + d]).mean()),
            "n",
            len(o["s"]),
            flush=True,
        )
else:
    print(co, tag, "train", tr0, tr1, "saved test", te0, te1, flush=True)
