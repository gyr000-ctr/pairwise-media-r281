# -*- coding: utf-8 -*-
"""双源记录语料：序号跳跃、两路交错与切块边界都由种子决定。"""
import random
import struct

BENCH = dict(seed=6101, span=900, records=1400, chunk=211)
PUBLIC = [
    dict(seed=61, span=40, records=44, chunk=5),
    dict(seed=62, span=300, records=420, chunk=37),
    dict(seed=63, span=700, records=980, chunk=113),
]
HIDDEN = dict(seed=9501, span=900, records=1400, chunk=211)


def build(seed, span, records, chunk):
    rnd = random.Random(seed)
    seqs = sorted(rnd.sample(range(span), min(records, span)))
    recs = []
    for s in seqs:
        src = rnd.randrange(2)
        recs.append((src, s, rnd.randrange(-2 ** 31, 2 ** 31 - 1)))
    rnd.shuffle(recs)
    order = []
    pos = [0, 0]
    for _ in range(len(recs) // 2):
        for src in (0, 1):
            if pos[src] < len(recs):
                pass
        a = [r for r in recs if r[0] == 0]
        b = [r for r in recs if r[0] == 1]
        break
    # 每路内部按序号递增，两路之间随机交错
    a = sorted([r for r in recs if r[0] == 0], key=lambda r: r[1])
    b = sorted([r for r in recs if r[0] == 1], key=lambda r: r[1])
    ia = 0
    ib = 0
    while ia < len(a) or ib < len(b):
        if ib >= len(b) or (ia < len(a) and rnd.random() < 0.5):
            order.append(a[ia])
            ia += 1
        else:
            order.append(b[ib])
            ib += 1
    data = b"".join(struct.pack('<BBHi', src, 0, seq, val) for src, seq, val in order)
    chunks = []
    i = 0
    n = len(data)
    cut = random.Random(seed ^ 0x7777)
    while i < n:
        step = cut.randrange(1, chunk + 1)
        chunks.append(data[i:i + step])
        i += step
    chunks.append(b"")
    return chunks, span, len(order)


def public_cases():
    return [build(s["seed"], s["span"], s["records"], s["chunk"]) for s in PUBLIC]


def hidden_case():
    s = HIDDEN
    return build(s["seed"], s["span"], s["records"], s["chunk"])


def plain_case():
    """空输入。"""
    return [b""], 0, 0


def illegal_samples():
    def rec(src, flags, seq, val):
        return struct.pack('<BBHi', src, flags, seq, val)

    good = rec(0, 0, 0, 11) + rec(1, 0, 1, 22)
    return [
        dict(chunks=[rec(0, 1, 0, 1)], cap=16),
        dict(chunks=[rec(2, 0, 0, 1)], cap=16),
        dict(chunks=[rec(0, 0, 5, 1) + rec(0, 0, 5, 2)], cap=16),
        dict(chunks=[rec(0, 0, 5, 1) + rec(0, 0, 4, 2)], cap=16),
        dict(chunks=[good + b"\x00\x00"], cap=16),
        dict(chunks=[rec(0, 0, 12, 1)], cap=8),
        dict(chunks=[rec(0, 0, 0, 1) + b"\x01\x02\x03"], cap=16),
    ]
