# -*- coding: utf-8 -*-
"""分片语料：下标区间、步长、增量个数与切块边界都由种子决定。"""
import random
import struct

BENCH = dict(seed=7101, dim=2048, records=520, chunk=977)
PUBLIC = [
    dict(seed=51, dim=256, records=40, chunk=13),
    dict(seed=52, dim=512, records=160, chunk=211),
    dict(seed=53, dim=1024, records=320, chunk=509),
]
HIDDEN = dict(seed=9401, dim=2048, records=520, chunk=977)
STEPS = (1, 1, 1, 1, 2, 3, 5)


def _record(rnd, dim, scale_bytes, shard):
    step = STEPS[rnd.randrange(len(STEPS))]
    count = rnd.randrange(1, 97)
    span = (count - 1) * step
    if span >= dim:
        count = 1
        span = 0
    start = rnd.randrange(0, dim - span)
    body = bytearray()
    body += struct.pack('<IHHH', start, step, count, shard)
    body += scale_bytes
    for _ in range(count):
        body += struct.pack('<h', rnd.randrange(-32768, 32768))
    return bytes(body)


def build(seed, dim, records, chunk):
    rnd = random.Random(seed)
    scale_bytes = struct.pack('<f', rnd.uniform(0.001, 0.02))
    data = bytearray()
    for r in range(records):
        data += _record(rnd, dim, scale_bytes, r & 0xFFFF)
    data = bytes(data)
    chunks = []
    i = 0
    n = len(data)
    cut = random.Random(seed ^ 0x3C3C)
    while i < n:
        step = cut.randrange(1, chunk + 1)
        chunks.append(data[i:i + step])
        i += step
    chunks.append(b"")
    return chunks, dim, records


def public_cases():
    return [build(s["seed"], s["dim"], s["records"], s["chunk"]) for s in PUBLIC]


def hidden_case():
    s = HIDDEN
    return build(s["seed"], s["dim"], s["records"], s["chunk"])


def plain_case():
    """空分片流。"""
    return [b""], 64, 0


def illegal_samples():
    good_scale = struct.pack('<f', 0.01)

    def rec(start, step, count, scale, payload):
        return struct.pack('<IHHH', start, step, count, 7) + scale + payload

    zero_count = rec(0, 1, 1, good_scale, b"\x01\x00")[:2] + b"\x00\x00" + \
        struct.pack('<H', 7) + good_scale + b"\x01\x00"
    zero_step = rec(0, 0, 1, good_scale, b"\x01\x00")
    out_range = rec(60, 4, 8, good_scale, b"\x00\x00" * 8)
    short_payload = rec(0, 1, 3, good_scale, b"\x01\x00")
    bad_scale = rec(0, 1, 1, struct.pack('<f', 0.0), b"\x01\x00")
    nan_scale = rec(0, 1, 1, struct.pack('<f', float('nan')), b"\x01\x00")
    two_scale = rec(0, 1, 1, good_scale, b"\x01\x00") + \
        rec(1, 1, 1, struct.pack('<f', 0.02), b"\x01\x00")
    return [
        dict(chunks=[zero_count], dim=64, obs=64),
        dict(chunks=[zero_step], dim=64, obs=64),
        dict(chunks=[out_range], dim=64, obs=64),
        dict(chunks=[short_payload], dim=64, obs=64),
        dict(chunks=[bad_scale], dim=64, obs=64),
        dict(chunks=[nan_scale], dim=64, obs=64),
        dict(chunks=[two_scale], dim=64, obs=64),
        dict(chunks=[rec(0, 1, 1, good_scale, b"\x00\x00")[:-1]], dim=64, obs=64),
        dict(chunks=[rec(0, 1, 1, good_scale, b"\x00\x00")], dim=8, obs=64),
    ]
