# -*- coding: utf-8 -*-
"""打印归约吞吐、加速比与峰值内存。"""
from array import array
import time
import tracemalloc

import cases
from core import reduce_shards
from core.gold import reduce_shards as gold_reduce


def probe(dim, total):
    return array('d', [0.0]) * dim


def measure(fn, chunks, dim, reps=3):
    out = probe(dim, 0)
    best = 1e9
    n = 0
    for _ in range(reps):
        t0 = time.perf_counter()
        n = fn(chunks, dim, out)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best, n, out


def main():
    chunks, dim, records = cases.hidden_case()
    try:
        t_cand, n, got = measure(reduce_shards, chunks, dim)
    except NotImplementedError:
        print("stub: reduce_shards 尚未实现")
        return
    t_gold, _, want = measure(gold_reduce, chunks, dim)
    out = probe(dim, 0)
    tracemalloc.start()
    reduce_shards(chunks, dim, out)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print("records      : %d" % n)
    print("bytes        : %d" % sum(len(c) for c in chunks))
    print("dim          : %d" % dim)
    print("match        : %s" % (list(got) == list(want)))
    print("peak_scratch : %d B" % peak)
    print("candidate    : %.0f record/s" % (n / t_cand))
    print("reference    : %.0f record/s" % (records / t_gold))
    print("speedup      : %.2fx" % (t_gold / t_cand))


main()
