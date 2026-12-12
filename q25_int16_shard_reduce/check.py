# -*- coding: utf-8 -*-
"""行为验收：逐分量一致、非法拒绝、八线程一致、内存与吞吐。"""
from array import array
import threading
import time
import tracemalloc

import cases
from core import reduce_shards
from core.gold import reduce_shards as gold_reduce

MAX_PEAK = 32 * 1024
MIN_SPEEDUP = 4.0


def run(fn, chunks, dim):
    out = array('d', [0.0]) * dim
    n = fn(chunks, dim, out)
    return n, out


def same(chunks, dim, records):
    n1, o1 = run(gold_reduce, chunks, dim)
    n2, o2 = run(reduce_shards, chunks, dim)
    assert n1 == n2 == records, "记录数 %d / %d != %d" % (n2, n1, records)
    assert list(o1) == list(o2), "末态参数与参照不逐位相同"


def timed(fn, chunks, dim, reps=2):
    out = array('d', [0.0]) * dim
    best = 1e9
    for _ in range(reps):
        t0 = time.perf_counter()
        fn(chunks, dim, out)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best


for _spec in cases.public_cases():
    same(*_spec)

chunks, dim, records = cases.plain_case()
assert reduce_shards(chunks, dim, array('d', [0.0]) * dim) == 0, "空分片流记录数不为 0"

chunks, dim, records = cases.hidden_case()
same(chunks, dim, records)

t_gold = timed(gold_reduce, chunks, dim)
t_cand = timed(reduce_shards, chunks, dim)
speedup = t_gold / t_cand
assert speedup >= MIN_SPEEDUP, "吞吐仅参照的 %.2f 倍" % speedup

out = array('d', [0.0]) * dim
tracemalloc.start()
reduce_shards(chunks, dim, out)
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("peak=%d speedup=%.2f records=%d" % (peak, speedup, records))
assert peak <= MAX_PEAK, "峰值常驻内存 %d B 超过上限 %d B" % (peak, MAX_PEAK)

for bad in cases.illegal_samples():
    try:
        reduce_shards(bad["chunks"], bad["dim"], array('d', [0.0]) * bad["obs"])
    except Exception:
        pass
    else:
        raise AssertionError("非法分片未被拒绝")

small = cases.public_cases()[1]
same(*small)


def thread_work(spec, sink):
    try:
        n, out = run(reduce_shards, spec[0], spec[1])
        sink.append((n, tuple(out)))
    except BaseException as exc:
        sink.append(repr(exc))


sink = []
threads = [threading.Thread(target=thread_work, args=(small, sink)) for _ in range(8)]
for t in threads:
    t.start()
for t in threads:
    t.join()
assert len(sink) == 8 and all(x == sink[0] for x in sink), "八线程归并与单线程不一致"
print("OK peak=%d speedup=%.2f" % (peak, speedup))
