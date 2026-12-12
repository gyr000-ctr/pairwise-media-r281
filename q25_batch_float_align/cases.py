# -*- coding: utf-8 -*-
"""批统计语料：批大小、样本分布与切块边界都由种子决定。"""
import random
import struct

BENCH = dict(seed=5101, batches=1400, maxn=320, chunk=977)
PUBLIC = [
    dict(seed=71, batches=20, maxn=8, chunk=3),
    dict(seed=72, batches=400, maxn=64, chunk=127),
    dict(seed=73, batches=900, maxn=256, chunk=977),
]
HIDDEN = dict(seed=9601, batches=1400, maxn=320, chunk=977)


def build(seed, batches, maxn, chunk):
    rnd = random.Random(seed)
    data = bytearray()
    for _ in range(batches):
        cnt = rnd.randrange(1, maxn + 1)
        data += struct.pack('<I', cnt)
        for _ in range(cnt):
            data += struct.pack('<f', rnd.uniform(0.5, 1.5))
    data = bytes(data)
    chunks = []
    i = 0
    n = len(data)
    cut = random.Random(seed ^ 0x2468)
    while i < n:
        step = cut.randrange(1, chunk + 1)
        chunks.append(data[i:i + step])
        i += step
    chunks.append(b"")
    return chunks, batches, n


def public_cases():
    return [build(s["seed"], s["batches"], s["maxn"], s["chunk"]) for s in PUBLIC]


def hidden_case():
    s = HIDDEN
    return build(s["seed"], s["batches"], s["maxn"], s["chunk"])


def long_case():
    """满长度大批：单批 65535 个样本。"""
    rnd = random.Random(9797)
    body = b"".join(struct.pack('<f', rnd.uniform(0.5, 1.5)) for _ in range(65535))
    data = struct.pack('<I', 65535) + body
    chunks = [data[i:i + 4096] for i in range(0, len(data), 4096)]
    return chunks, 1, len(data)


def plain_case():
    """空输入。"""
    return [b""], 0, 0


def illegal_samples():
    def batch(cnt, body):
        return struct.pack('<I', cnt) + body

    good = b"\x00\x00\x80\x3f"
    return [
        dict(chunks=[batch(0, b"")], cap=4),
        dict(chunks=[batch(3, b"\x00\x00\x80\x3f")], cap=4),
        dict(chunks=[batch(1, struct.pack('<f', float('nan')))], cap=4),
        dict(chunks=[batch(1, struct.pack('<f', float('inf')))], cap=4),
        dict(chunks=[batch(2, struct.pack('<f', float('-inf')))], cap=4),
        dict(chunks=[b"\x01\x00"], cap=4),
        dict(chunks=[batch(1, good) + b"\x01\x00\x00"], cap=4),
        dict(chunks=[batch(1, good) + batch(1, good)], cap=1),
    ]
