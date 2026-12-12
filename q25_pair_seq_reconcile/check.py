# -*- coding: utf-8 -*-
"""行为验收：逐序号一致、非法拒绝、八线程一致、内存与吞吐。"""
from array import array
import threading
import time
import tracemalloc

import cases
from core import reconcile
from core.gold import reconcile as gold_reconcile

MAX_PEAK = 4 * 1024
MIN_SPEEDUP = 5.0


def run(fn, chunks, span, extra=8):
    a = array('i', [0]) * (span + extra)
    b = array('i', [0]) * (span + extra)
    meta = array('q', [0]) * 4
    n = fn(chunks, a, b, meta)
    return n, a, b, meta


def same(chunks, span, records):
    n1, a1, b1, m1 = run(gold_reconcile, chunks, span)
    n2, a2, b2, m2 = run(reconcile, chunks, span)
    assert n1 == n2 == span, "跨度 %d / %d != %d" % (n2, n1, span)
    assert list(a1) == list(a2), "A 路序列与参照不一致"
    assert list(b1) == list(b2), "B 路序列与参照不一致"
    assert list(m1) == list(m2), "对账统计与参照不一致: %r %r" % (list(m1), list(m2))


def timed(fn, chunks, span, reps=2):
    best = 1e9
    for _ in range(reps):
        a = array('i', [0]) * (span + 8)
        b = array('i', [0]) * (span + 8)
        meta = array('q', [0]) * 4
        t0 = time.perf_counter()
        fn(chunks, a, b, meta)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best


for _spec in cases.public_cases():
    same(*_spec)

chunks, span, records = cases.plain_case()
assert reconcile(chunks, array('i', [0]) * 4, array('i', [0]) * 4, array('q', [0]) * 4) == 0, \
    "空输入跨度不为 0"

chunks, span, records = cases.hidden_case()
same(chunks, span, records)

t_gold = timed(gold_reconcile, chunks, span)
t_cand = timed(reconcile, chunks, span)
speedup = t_gold / t_cand
assert speedup >= MIN_SPEEDUP, "吞吐仅参照的 %.2f 倍" % speedup

a = array('i', [0]) * (span + 8)
b = array('i', [0]) * (span + 8)
meta = array('q', [0]) * 4
tracemalloc.start()
reconcile(chunks, a, b, meta)
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("peak=%d speedup=%.2f records=%d" % (peak, speedup, records))
assert peak <= MAX_PEAK, "峰值常驻内存 %d B 超过上限 %d B" % (peak, MAX_PEAK)

for bad in cases.illegal_samples():
    try:
        reconcile(bad["chunks"], array('i', [0]) * bad["cap"],
                  array('i', [0]) * bad["cap"], array('q', [0]) * 4)
    except Exception:
        pass
    else:
        raise AssertionError("非法记录未被拒绝")

small = cases.public_cases()[0]
same(*small)


def thread_work(spec, sink):
    try:
        n, a, b, m = run(reconcile, spec[0], spec[1])
        sink.append((n, tuple(a), tuple(b), tuple(m)))
    except BaseException as exc:
        sink.append(repr(exc))


sink = []
threads = [threading.Thread(target=thread_work, args=(small, sink)) for _ in range(8)]
for t in threads:
    t.start()
for t in threads:
    t.join()
assert len(sink) == 8 and all(x == sink[0] for x in sink), "八线程对账与单线程不一致"
print("OK peak=%d speedup=%.2f" % (peak, speedup))
