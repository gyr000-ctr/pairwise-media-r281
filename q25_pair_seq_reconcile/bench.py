# -*- coding: utf-8 -*-
"""打印对账吞吐、加速比与峰值内存。"""
from array import array
import time
import tracemalloc

import cases
from core import reconcile
from core.gold import reconcile as gold_reconcile


def run(fn, chunks, span, extra=8):
    a = array('i', [0]) * (span + extra)
    b = array('i', [0]) * (span + extra)
    meta = array('q', [0]) * 4
    n = fn(chunks, a, b, meta)
    return n, a, b, meta


def measure(fn, chunks, span, reps=3):
    best = 1e9
    got = None
    for _ in range(reps):
        t0 = time.perf_counter()
        got = run(fn, chunks, span)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best, got


def main():
    chunks, span, records = cases.hidden_case()
    try:
        t_cand, got = measure(reconcile, chunks, span)
    except NotImplementedError:
        print("stub: reconcile 尚未实现")
        return
    t_gold, want = measure(gold_reconcile, chunks, span)
    a = array('i', [0]) * (span + 8)
    b = array('i', [0]) * (span + 8)
    meta = array('q', [0]) * 4
    tracemalloc.start()
    reconcile(chunks, a, b, meta)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print("records      : %d" % records)
    print("bytes        : %d" % sum(len(c) for c in chunks))
    print("span         : %d" % span)
    print("meta         : %r" % (list(got[3]),))
    print("match        : %s" % (list(got[1]) == list(want[1]) and list(got[2]) == list(want[2])))
    print("peak_scratch : %d B" % peak)
    print("candidate    : %.0f record/s" % (records / t_cand))
    print("reference    : %.0f record/s" % (records / t_gold))
    print("speedup      : %.2fx" % (t_gold / t_cand))


main()
