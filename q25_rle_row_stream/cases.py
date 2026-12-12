# -*- coding: utf-8 -*-
"""行压缩扫描线语料：行宽、行号跳跃与切块边界都由种子决定。"""
import random

BENCH = dict(seed=9101, rows=1500, width=768, chunk=977)
PUBLIC = [
    dict(seed=41, rows=30, width=64, chunk=7),
    dict(seed=42, rows=280, width=257, chunk=97),
    dict(seed=43, rows=800, width=512, chunk=997),
]
HIDDEN = dict(seed=9301, rows=1500, width=768, chunk=977)


def _runs(rnd, width):
    body = bytearray()
    left = width
    while left:
        m = rnd.randrange(1, min(128, left) + 1)
        if rnd.random() < 0.5:
            body.append(m - 1)
            for _ in range(m):
                body.append(rnd.getrandbits(8))
        else:
            body.append(0x80 + m - 1)
            body.append(rnd.getrandbits(8))
        left -= m
    return bytes(body)


def build(seed, rows, width, chunk):
    rnd = random.Random(seed)
    data = bytearray()
    row_no = -1
    for _ in range(rows):
        row_no += rnd.randrange(1, 4)
        comp = _runs(rnd, width)
        data.append(row_no & 0xFF)
        data.append(row_no >> 8)
        data.append(len(comp) & 0xFF)
        data.append(len(comp) >> 8)
        data += comp
    data = bytes(data)
    chunks = []
    i = 0
    n = len(data)
    cut = random.Random(seed ^ 0x5A5A)
    while i < n:
        step = cut.randrange(1, chunk + 1)
        chunks.append(data[i:i + step])
        i += step
    chunks.append(b"")
    return chunks, width, rows * width


def public_cases():
    return [build(s["seed"], s["rows"], s["width"], s["chunk"]) for s in PUBLIC]


def hidden_case():
    s = HIDDEN
    return build(s["seed"], s["rows"], s["width"], s["chunk"])


def plain_case():
    """空输入退化语料。"""
    return [b""], 8, 0


def illegal_samples():
    lit4 = b"\x03" + b"ABCD"

    def row(no, comp):
        return bytes([no & 0xFF, no >> 8, len(comp) & 0xFF, len(comp) >> 8]) + comp

    ok = row(0, lit4)
    down = row(5, lit4) + row(3, lit4)
    return [
        dict(chunks=[row(0, b"")], width=4, cap=4, vcap=16),
        dict(chunks=[down], width=4, cap=4, vcap=16),
        dict(chunks=[b"\x00\x00\x05\x00\x03AB"], width=4, cap=4, vcap=16),
        dict(chunks=[b"\x00\x00\x03\x00\x05\x41\x42"], width=4, cap=4, vcap=16),
        dict(chunks=[b"\x00\x00\x01\x00\x80"], width=4, cap=4, vcap=16),
        dict(chunks=[b"\x00\x00\x02\x00\x81A"], width=4, cap=4, vcap=16),
        dict(chunks=[ok], width=4, cap=0, vcap=16),
        dict(chunks=[ok], width=4, cap=4, vcap=2),
        dict(chunks=[b"\x00\x00"], width=4, cap=4, vcap=16),
    ]
