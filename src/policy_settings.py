"""시험에 쓴 고정 설정: 내 주문 정보 5개, 시장 정보 18개, 계수를 함께 쓰는 남은 시간 구간"""

from learner import *
import multiprocessing as mp

OWN = ["logq", "frac", "dist", "logc", "qxbehind"]
ALL = [
    "imb",
    "cnt",
    "dep5",
    "spr",
    "flow1",
    "flow5",
    "pret1",
    "pret5",
    "sret1",
    "sret5",
    "bas60",
    "bas600",
    "bas3600",
    "vol60",
    "sflow1",
    "sflow5",
    "lown",
    "lopp",
]
B2 = [(1, 1), (2, 2), (3, 4), (5, 7), (8, 12), (13, 20), (21, 40), (41, 100), (101, 4000)]
