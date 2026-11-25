"""Inspect and compare editor captures saved as base64 PNG text files.

usage:
  python pngdiff.py stat <capture.txt>...         mean RGB, default-material check
  python pngdiff.py pair <a.txt> <b.txt>          mean absolute per-pixel RGB difference
  python pngdiff.py triples <dir>                 judge <name>__o1/__s/__o2.txt sets
  python pngdiff.py png <capture.txt> <out.png>   decode to a viewable PNG

A capture is the default material when it is flat mid grey (at most two colours, every channel
about 96) -- a shader still compiling or one that failed. Triples: reference, target, reference
captured in one call; the target is the same when both of its differences are no larger than
the references' own difference (with a floor of 1.0 for capture noise). A default-material
capture leaves the set unjudged.
"""
import base64
import glob
import os
import struct
import sys
import zlib

FLOOR = 1.0


def load(path):
    return base64.b64decode(open(path, encoding="ascii").read().strip())


def decode(path):
    raw = load(path)
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path}: not a PNG")
    pos, idat = 8, b""
    while pos < len(raw):
        n, kind = struct.unpack(">I4s", raw[pos:pos + 8])
        body = raw[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
            if depth != 8 or ctype not in (2, 6):
                raise ValueError(f"{path}: unsupported PNG depth {depth} type {ctype}")
            bpp = 3 if ctype == 2 else 4
        elif kind == b"IDAT":
            idat += body
        pos += 12 + n
    data, stride = zlib.decompress(idat), w * bpp
    rows, prev = [], bytearray(stride)
    for y in range(h):
        f = data[y * (stride + 1)]
        line = bytearray(data[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b, c = prev[i], (prev[i - bpp] if i >= bpp else 0)
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line)
        prev = line
    return w, h, bpp, rows


def stat(path):
    w, h, bpp, rows = decode(path)
    total, colours = [0, 0, 0], set()
    for r in rows:
        for x in range(0, len(r), bpp):
            for k in range(3):
                total[k] += r[x + k]
            if len(colours) < 3:
                colours.add(bytes(r[x:x + 3]))
    n = w * h
    mean = [round(v / n, 1) for v in total]
    grey = len(colours) <= 2 and all(90 <= m <= 102 for m in mean) and max(mean) - min(mean) < 1
    return {"mean": mean, "default_material": grey}


def pair(a, b):
    wa, ha, ba, ra = decode(a)
    wb, hb, bb, rb = decode(b)
    if (wa, ha) != (wb, hb):
        raise ValueError("size mismatch")
    tot = 0
    for y in range(ha):
        for x in range(wa):
            tot += sum(abs(ra[y][x * ba + k] - rb[y][x * bb + k]) for k in range(3)) / 3
    return round(tot / (wa * ha), 2)


def triples(root):
    counts = {"SAME": 0, "DIFFERENT": 0, "UNJUDGED": 0}
    for o1 in sorted(glob.glob(os.path.join(root, "*__o1.txt"))):
        name = os.path.basename(o1)[: -len("__o1.txt")]
        s, o2 = o1.replace("__o1", "__s"), o1.replace("__o1", "__o2")
        grey = [os.path.basename(f) for f in (o1, s, o2) if stat(f)["default_material"]]
        if grey:
            verdict, detail = "UNJUDGED", f"default material: {', '.join(grey)}"
        else:
            ref, d1, d2 = pair(o1, o2), pair(o1, s), pair(s, o2)
            limit = max(FLOOR, ref)
            verdict = "SAME" if d1 <= limit and d2 <= limit else "DIFFERENT"
            detail = f"ref1-target {d1}  target-ref2 {d2}  ref1-ref2 {ref}"
        counts[verdict] += 1
        print(f"{verdict:9} {name}  {detail}")
    print(counts)


if __name__ == "__main__":
    mode, *args = sys.argv[1:] or ["-h"]
    if mode == "stat":
        for p in args:
            print(os.path.basename(p), stat(p))
    elif mode == "pair":
        print(pair(*args))
    elif mode == "triples":
        triples(args[0])
    elif mode == "png":
        open(args[1], "wb").write(load(args[0]))
    else:
        print(__doc__)
