#!/usr/bin/env python3
"""Compare bloodmagick with a reference ImageMagick, bit by bit.

Each case runs the same arguments through both programs. If the reference refuses, bloodmagick
must exit with the same code. Otherwise two things must match:

  samples  the in-memory 32-bit float samples (ImageMagick's own .cache dump)
  file     the bytes of the written PNM file

This tool deliberately shares no code with bloodmagick. It needs only Python 3.

  python3 tests/compat/compare.py --reference /path/to/magick --bloodmagick build/bloodmagick
"""
import argparse
import itertools
import json
import os
import random
import struct
import subprocess
import sys
import tempfile

TUPLES = {1: "GRAYSCALE", 2: "GRAYSCALE_ALPHA", 3: "RGB", 4: "RGB_ALPHA"}


def write_input(path, w, h, ch, depth, kind, seed):
    rng = random.Random(seed)
    top = 255 if depth == 8 else 65535
    out = []
    for y in range(h):
        for x in range(w):
            for c in range(ch):
                if kind == "noise":
                    v = rng.randint(0, top)
                elif kind == "smooth":
                    v = (x * top // max(1, w - 1) + y * top // max(1, h - 1) * (c + 1)) % (top + 1)
                else:  # hard edges; with alpha, large fully transparent areas
                    v = top if ((x // 3 + y // 5 + c) % 2) else 0
                out.append(v)
    body = bytes(out) if depth == 8 else struct.pack(f">{len(out)}H", *out)
    if ch in (1, 3):
        head = f"P{5 if ch == 1 else 6}\n{w} {h}\n{top}\n"
    else:
        head = f"P7\nWIDTH {w}\nHEIGHT {h}\nDEPTH {ch}\nMAXVAL {top}\nTUPLTYPE {TUPLES[ch]}\nENDHDR\n"
    with open(path, "wb") as f:
        f.write(head.encode() + body)


def cases():
    """(name, input spec, arguments)"""
    exts = {1: "pgm", 2: "pam", 3: "ppm", 4: "pam"}
    sizes = [(1, 1), (1, 17), (23, 1), (7, 5), (64, 48), (101, 67)]
    geometries = ["1x1!", "3x9!", "50%", "33.3%", "150%", "200x20!", "20x200!", "40", "x31", "64x48", "64x48!", "97x89!"]
    filters = [None, "Lanczos", "Mitchell", "Catrom", "Triangle"]
    kinds = ["noise", "smooth", "edges"]
    n = 0
    for (w, h), ch, depth, geo, flt in itertools.product(sizes, (1, 2, 3, 4), (8, 16), geometries, filters):
        kind = kinds[n % 3]
        n += 1
        args = (["-filter", flt] if flt else []) + ["-resize", geo]
        yield f"{w}x{h} ch{ch} {depth}-bit {kind} {' '.join(args)}", (w, h, ch, depth, kind, n % 7), args, exts[ch]
    # Geometry flags, on one image each way round.
    flags = ["30x40>", "300x400>", "30x400>", "30x40<", "300x400<", "30x400<", "30x40^", "300x20^", "40^", "x40^",
             "50%x80%", "50x80%", "x50%", "25.5%", "900@", "900@>", "90000@", "12.6x7.4!", "1", "x1", "0.4%", "400x", "63x47",
             "20%^", "33x17>!", "77x^", "X20", "150%>", "10x10^>"]
    for (w, h), geo in itertools.product([(64, 48), (31, 77)], flags):
        yield f"{w}x{h} geometry {geo}", (w, h, 3, 8, "noise", 3), ["-resize", geo], "ppm"
    # Several operations and settings in order.
    for args in (["-resize", "50%", "-resize", "200%"],
                 ["-filter", "Lanczos", "-resize", "30x30!", "-filter", "Catrom", "-resize", "45x20!"],
                 ["-filter", "Lanczos", "+filter", "-resize", "120%"],
                 ["-resize", "64x48", "-resize", "10x10!"]):
        yield f"sequence {' '.join(args)}", (64, 48, 3, 16, "noise", 5), args, "ppm"
    # A few larger images, where the four-row and 32-sample blocks repeat many times.
    for ch, geo, flt in itertools.product((1, 3, 4), ("37%", "211x633!", "641x80!", "130%"), (None, "Lanczos")):
        args = (["-filter", flt] if flt else []) + ["-resize", geo]
        yield f"503x377 ch{ch} {' '.join(args)}", (503, 377, ch, 8, "noise", ch), args, exts[ch]


def read_cache(stem):
    with open(stem + ".mpc", "rb") as f:
        head = f.read().split(b":\x1a")[0].decode("latin-1")
    fields = dict(p.split("=", 1) for p in head.split() if "=" in p)
    with open(stem + ".cache", "rb") as f:
        return (int(fields["columns"]), int(fields["rows"]), int(fields["number-channels"])), f.read()


def ulps(a, b):
    """Largest distance between two sample buffers, in units in the last place, and how many differ."""
    n = len(a) // 4
    worst = count = 0
    for x, y in zip(struct.unpack(f"<{n}i", a), struct.unpack(f"<{n}i", b)):
        if x != y:
            count += 1
            x, y = (v if v >= 0 else -(v & 0x7FFFFFFF) for v in (x, y))
            worst = max(worst, abs(x - y))
    return worst, count


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--reference", required=True)
    p.add_argument("--bloodmagick", required=True)
    p.add_argument("--plain", action="store_true", help="test the plain resize instead of the fast one")
    p.add_argument("--only", default="", help="run cases whose name contains this")
    p.add_argument("--json", help="write a report here")
    p.add_argument("--show", type=int, default=10, help="failures to print")
    a = p.parse_args()
    env = dict(os.environ, MAGICK_THREAD_LIMIT="1")
    failures, total, refused, seen = [], 0, 0, {}
    with tempfile.TemporaryDirectory() as tmp:
        def at(name):
            return os.path.join(tmp, name)

        def run(cmd):
            return subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)

        for name, spec, args, ext in cases():
            if a.only not in name:
                continue
            total += 1
            if spec not in seen:
                seen[spec] = at(f"in{len(seen)}.{ext}")
                write_input(seen[spec], *spec)
            src = seen[spec]
            for f in ("ref.mpc", "ref.cache", "our.f32", f"ref.{ext}", f"our.{ext}"):
                if os.path.exists(at(f)):
                    os.remove(at(f))
            extra = ["-define", "bloodmagick:plain=1"] if a.plain else []
            r1 = run([a.reference, src, *args, at("ref.mpc")])
            r2 = run([a.reference, src, *args, at(f"ref.{ext}")])
            o1 = run([a.bloodmagick, src, *extra, *args, "samples:" + at("our.f32")])
            o2 = run([a.bloodmagick, src, *extra, *args, at(f"our.{ext}")])
            why = None
            if r1.returncode or r2.returncode:
                # Agreeing to refuse counts, but is reported apart from identical pixels.
                refused += 1
                if (r1.returncode, r2.returncode) != (o1.returncode, o2.returncode):
                    why = f"exit codes differ: {r1.returncode} and {o1.returncode}; reference said: {r1.stderr.strip()}"
                elif os.path.exists(at(f"ref.{ext}")) != os.path.exists(at(f"our.{ext}")):
                    why = "both failed, but only one wrote a file"
            elif o1.returncode or o2.returncode:
                why = f"bloodmagick failed: {(o1.stderr or o2.stderr).strip()}"
            else:
                shape, want = read_cache(at("ref"))
                with open(at("our.f32"), "rb") as f:
                    got = f.read()
                if len(got) != len(want):
                    why = f"size differs: want {shape} ({len(want)} bytes), got {len(got)} bytes"
                elif got != want:
                    worst, count = ulps(want, got)
                    why = f"{count} of {len(want) // 4} samples differ, by up to {worst} ulp"
                else:
                    with open(at(f"ref.{ext}"), "rb") as f, open(at(f"our.{ext}"), "rb") as g:
                        if f.read() != g.read():
                            why = "samples match but the written files differ"
            if why:
                failures.append({"case": name, "why": why})
                if len(failures) <= a.show:
                    print(f"FAIL {name}\n     {why}")
    print(f"{total - len(failures)} of {total} cases agree ({refused} of the {total} are inputs the reference refuses)")
    if a.json:
        version = subprocess.run([a.reference, "-version"], capture_output=True, text=True).stdout.splitlines()[0]
        with open(a.json, "w") as f:
            json.dump({"reference": version, "total": total, "refused_by_reference": refused, "failures": failures}, f, indent=1)
    if total == 0:
        print("no case matched", file=sys.stderr)
    return 1 if failures or total == 0 else 0


if __name__ == "__main__":
    sys.exit(main())
