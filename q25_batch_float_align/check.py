# -*- coding: utf-8 -*-
"""行为验收：批统计一致、非法拒绝、八线程一致、内存与吞吐。"""
from array import array
import threading
import time
import tracemalloc

import cases
from core import align_batches
from core.gold import align_batches as gold_align

MAX_PEAK = 16 * 1024
MIN_SPEEDUP = 3.0


def run(fn, chunks, batches):
    cnt = array('q', [0]) * (batches + 4)
    mean = array('d', [0.0]) * (batches + 4)
    amax = array('d', [0.0]) * (batches + 4)
    n = fn(chunks, cnt, mean, amax)
    return n, cnt, mean, amax


def same(chunks, batches, nbytes):
    n1, c1, m1, x1 = run(gold_align, chunks, batches)
    n2, c2, m2, x2 = run(align_batches, chunks, batches)
    assert n1 == n2 == batches, "批数 %d / %d != %d" % (n2, n1, batches)
    assert list(c1[:n1]) == list(c2[:n2]), "批样本数与参照不一致"
    assert list(x1[:n1]) == list(x2[:n2]), "绝对值最大值与参照不逐位相同"
    for a, b in zip(m1[:n1], m2[:n2]):
        assert abs(a - b) <= 1e-12 * max(1.0, abs(a)), "批均值与参照偏差 %r" % (abs(a - b),)


def timed(fn, chunks, batches, reps=2):
    cnt = array('q', [0]) * (batches + 4)
    mean = array('d', [0.0]) * (batches + 4)
    amax = array('d', [0.0]) * (batches + 4)
    best = 1e9
    for _ in range(reps):
        t0 = time.perf_counter()
        fn(chunks, cnt, mean, amax)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best


for _spec in cases.public_cases():
    same(*_spec)

chunks, batches, nbytes = cases.plain_case()
assert align_batches(chunks, array('q', [0]) * 4, array('d', [0.0]) * 4,
                     array('d', [0.0]) * 4) == 0, "空输入批数不为 0"

chunks, batches, nbytes = cases.long_case()
same(chunks, batches, nbytes)

chunks, batches, nbytes = cases.hidden_case()
same(chunks, batches, nbytes)

t_gold = timed(gold_align, chunks, batches)
t_cand = timed(align_batches, chunks, batches)
speedup = t_gold / t_cand
assert speedup >= MIN_SPEEDUP, "吞吐仅参照的 %.2f 倍" % speedup

cnt = array('q', [0]) * (batches + 4)
mean = array('d', [0.0]) * (batches + 4)
amax = array('d', [0.0]) * (batches + 4)
tracemalloc.start()
align_batches(chunks, cnt, mean, amax)
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("peak=%d speedup=%.2f batches=%d" % (peak, speedup, batches))
assert peak <= MAX_PEAK, "峰值常驻内存 %d B 超过上限 %d B" % (peak, MAX_PEAK)

for bad in cases.illegal_samples():
    try:
        align_batches(bad["chunks"], array('q', [0]) * bad["cap"],
                      array('d', [0.0]) * bad["cap"],
                      array('d', [0.0]) * bad["cap"])
    except Exception:
        pass
    else:
        raise AssertionError("非法批次未被拒绝")

small = cases.public_cases()[1]
same(*small)


def thread_work(spec, sink):
    try:
        n, cnt, mean, amax = run(align_batches, spec[0], spec[1])
        sink.append((n, tuple(cnt[:n]), tuple(round(x, 15) for x in mean[:n]), tuple(amax[:n])))
    except BaseException as exc:
        sink.append(repr(exc))


sink = []
threads = [threading.Thread(target=thread_work, args=(small, sink)) for _ in range(8)]
for t in threads:
    t.start()
for t in threads:
    t.join()
assert len(sink) == 8 and all(x == sink[0] for x in sink), "八线程统计与单线程不一致"
print("OK peak=%d speedup=%.2f" % (peak, speedup))
