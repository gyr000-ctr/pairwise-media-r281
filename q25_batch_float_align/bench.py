# -*- coding: utf-8 -*-
"""打印批统计吞吐、加速比与峰值内存。"""
from array import array
import time
import tracemalloc

import cases
from core import align_batches
from core.gold import align_batches as gold_align


def measure(fn, chunks, batches, reps=3):
    cnt = array('q', [0]) * (batches + 4)
    mean = array('d', [0.0]) * (batches + 4)
    amax = array('d', [0.0]) * (batches + 4)
    best = 1e9
    n = 0
    for _ in range(reps):
        t0 = time.perf_counter()
        n = fn(chunks, cnt, mean, amax)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best, n, mean, amax


def main():
    chunks, batches, nbytes = cases.hidden_case()
    try:
        t_cand, n, mean, amax = measure(align_batches, chunks, batches)
    except NotImplementedError:
        print("stub: align_batches 尚未实现")
        return
    t_gold, _, gmean, gamax = measure(gold_align, chunks, batches)
    cnt = array('q', [0]) * (batches + 4)
    mean = array('d', [0.0]) * (batches + 4)
    amax = array('d', [0.0]) * (batches + 4)
    tracemalloc.start()
    align_batches(chunks, cnt, mean, amax)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print("batches      : %d" % n)
    print("bytes        : %d" % nbytes)
    print("mean[0..3]   : %r" % (list(mean[:3]),))
    print("match        : %s" % (max(abs(a - b) for a, b in zip(mean[:n], gmean[:n])) <= 1e-12
                                 and list(amax[:n]) == list(gamax[:n])))
    print("peak_scratch : %d B" % peak)
    print("candidate    : %.0f batch/s" % (n / t_cand))
    print("reference    : %.0f batch/s" % (batches / t_gold))
    print("speedup      : %.2fx" % (t_gold / t_cand))


main()
