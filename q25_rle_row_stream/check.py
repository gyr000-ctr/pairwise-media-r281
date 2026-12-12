# -*- coding: utf-8 -*-
"""行为验收：切块等价、非法拒绝、八线程一致、内存与吞吐。"""
from array import array
import threading
import time
import tracemalloc

import cases
from core import decode_rows
from core.gold import decode_rows as gold_decode

MAX_PEAK = 12 * 1024
MIN_SPEEDUP = 3.0


def run(fn, chunks, width, total, rows_hint):
    off = array('q', [0]) * (rows_hint + 4)
    rws = array('q', [0]) * (rows_hint + 4)
    pix = bytearray(total)
    n = fn(chunks, width, pix, off, rws)
    return n, pix, off, rws


def same(chunks, width, total, rows_hint):
    n1, p1, o1, r1 = run(gold_decode, chunks, width, total, rows_hint)
    n2, p2, o2, r2 = run(decode_rows, chunks, width, total, rows_hint)
    assert n1 == n2, "行数 %d != %d" % (n2, n1)
    assert list(r1[:n1]) == list(r2[:n2]), "行号与参照不一致"
    assert list(o1[:n1]) == list(o2[:n2]), "行起始偏移与参照不一致"
    assert p1 == p2, "像素内容与参照不一致"


def timed(fn, chunks, width, total, rows_hint, reps=2):
    off = array('q', [0]) * (rows_hint + 4)
    rws = array('q', [0]) * (rows_hint + 4)
    pix = bytearray(total)
    best = 1e9
    for _ in range(reps):
        t0 = time.perf_counter()
        fn(chunks, width, pix, off, rws)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best


for _spec in cases.public_cases():
    same(_spec[0], _spec[1], _spec[2], _spec[2] // _spec[1])

chunks, width, total = cases.plain_case()
off = array('q', [0]) * 4
rws = array('q', [0]) * 4
assert decode_rows(chunks, width, bytearray(total), off, rws) == 0, "空输入行数不为 0"

chunks, width, total = cases.hidden_case()
rows_hint = total // width
same(chunks, width, total, rows_hint)

t_gold = timed(gold_decode, chunks, width, total, rows_hint)
t_cand = timed(decode_rows, chunks, width, total, rows_hint)
speedup = t_gold / t_cand
assert speedup >= MIN_SPEEDUP, "吞吐仅参照的 %.2f 倍" % speedup

off = array('q', [0]) * (rows_hint + 4)
rws = array('q', [0]) * (rows_hint + 4)
pix = bytearray(total)
tracemalloc.start()
decode_rows(chunks, width, pix, off, rws)
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("peak=%d speedup=%.2f rows=%d" % (peak, speedup, rows_hint))
assert peak <= MAX_PEAK, "峰值常驻内存 %d B 超过上限 %d B" % (peak, MAX_PEAK)

for bad in cases.illegal_samples():
    try:
        decode_rows(bad["chunks"], bad["width"],
                    bytearray(bad["vcap"]),
                    array('q', [0]) * bad["cap"],
                    array('q', [0]) * bad["cap"])
    except Exception:
        pass
    else:
        raise AssertionError("非法输入未被拒绝")

small = cases.public_cases()[0]
same(small[0], small[1], small[2], small[2] // small[1])


def thread_work(spec, sink):
    try:
        n, pix, off, rws = run(decode_rows, spec[0], spec[1], spec[2], 320)
        sink.append((n, bytes(pix), tuple(off[:n]), tuple(rws[:n])))
    except BaseException as exc:
        sink.append(repr(exc))


sink = []
threads = [threading.Thread(target=thread_work, args=(small, sink)) for _ in range(8)]
for t in threads:
    t.start()
for t in threads:
    t.join()
assert len(sink) == 8 and all(x == sink[0] for x in sink), "八线程结果与单线程不一致"
print("OK peak=%d speedup=%.2f" % (peak, speedup))
