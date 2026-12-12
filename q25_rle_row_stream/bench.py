# -*- coding: utf-8 -*-
"""打印行吞吐、加速比与峰值内存。"""
from array import array
import time
import tracemalloc

import cases
from core import decode_rows
from core.gold import decode_rows as gold_decode


def measure(fn, chunks, width, total, reps=3):
    off = array('q', [0]) * 8
    rows = array('q', [0]) * 8
    pix = bytearray(total)
    best = 1e9
    n = 0
    for _ in range(reps):
        t0 = time.perf_counter()
        n = fn(chunks, width, pix, off, rows)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best, n


def main():
    chunks, width, total = cases.hidden_case()
    rows = total // width
    off = array('q', [0]) * (rows + 4)
    rws = array('q', [0]) * (rows + 4)
    pix = bytearray(total)
    try:
        t0 = time.perf_counter()
        n = decode_rows(chunks, width, pix, off, rws)
        t_cand = time.perf_counter() - t0
    except NotImplementedError:
        print("stub: decode_rows 尚未实现")
        return
    goff = array('q', [0]) * (rows + 4)
    grows = array('q', [0]) * (rows + 4)
    gpix = bytearray(total)
    t0 = time.perf_counter()
    gold_decode(chunks, width, gpix, goff, grows)
    t_gold = time.perf_counter() - t0
    tracemalloc.start()
    decode_rows(chunks, width, pix, off, rws)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print("rows         : %d" % n)
    print("bytes        : %d" % sum(len(c) for c in chunks))
    print("pixels       : %d" % total)
    print("match        : %s" % (gpix == pix and list(goff[:n]) == list(off[:n])))
    print("peak_scratch : %d B" % peak)
    print("candidate    : %.0f row/s" % (n / t_cand))
    print("reference    : %.0f row/s" % (rows / t_gold))
    print("speedup      : %.2fx" % (t_gold / t_cand))


main()
