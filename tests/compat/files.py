#!/usr/bin/env python3
"""Check image files both ways: files ImageMagick wrote must read the same here, and files written
here must read back right in ImageMagick. With --fuzz N, also feeds N damaged files to bloodmagick,
which must refuse or read them without crashing or hanging.

  python3 tests/compat/files.py --reference /path/to/magick --bloodmagick build/bloodmagick [--fuzz 2000]
"""
import argparse
import collections
import os
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import suite  # noqa: E402

# Name, input, and how ImageMagick is told to write it.
READ = [
    ("rgb.png", "A", ""), ("rgba.png", "T", ""), ("gray.png", "G", ""), ("palette.png", "L", "-type palette"), ("deep.png", "T", "-depth 16 PNG64:"),
    ("one-bit.png", "M", "-threshold 50%"), ("interlaced.png", "A", "-interlace line"), ("rgb.jpg", "A", ""), ("gray.jpg", "G", ""), ("small-chroma.jpg", "A", "-quality 60"),
    ("tall-chroma.jpg", "A", "-sampling-factor 2x1"), ("progressive.jpg", "A", "-interlace plane"),
    ("j1x1.jpg", "A", "-sampling-factor 1x1 -quality 85"), ("j2x1.jpg", "A", "-sampling-factor 2x1 -quality 85"),
    ("j2x2.jpg", "A", "-sampling-factor 2x2 -quality 85"), ("j1x2.jpg", "A", "-sampling-factor 1x2 -quality 85"),
    ("odd-2x2.jpg", "A", "-resize 123x97! -sampling-factor 2x2 -quality 85"), ("odd-1x2.jpg", "A", "-resize 123x97! -sampling-factor 1x2 -quality 85"),
    ("odd-prog.jpg", "A", "-resize 123x97! -interlace plane -sampling-factor 2x2 -quality 85"), ("odd-gray.jpg", "G", "-resize 123x97! -quality 85"),
    ("flat.gif", "L", ""), ("interlaced.gif", "L", "-interlace gif"), ("clear.gif", "T", ""),
    ("plain.tif", "A", "-compress none"), ("lzw.tif", "A", "-compress lzw"), ("zip.tif", "T", "-compress zip"), ("runs.tif", "L", "-compress rle"), ("gray.tif", "G", ""),
    ("rgb.bmp", "A", "BMP3:"), ("rgba.bmp", "T", ""), ("palette.bmp", "L", "-type palette BMP3:"), ("a.ico", "L", ""), ("clear.ico", "T", "-resize 32x32"),
    ("lossy.webp", "A", ""), ("lossless.webp", "T", "-define webp:lossless=true"), ("clear.webp", "T", ""), ("a.ppm", "A", ""), ("a.pgm", "G", ""), ("a.pam", "T", ""), ("a.qoi", "T", ""),
]
# Name, input, options, and whether the format keeps every pixel.
WRITE = [
    ("a.png", "A", "", True), ("b.png", "T", "", True), ("c.png", "G", "", True), ("d.png", "L", "", True), ("a.bmp", "A", "", True), ("b.bmp", "T", "", True), ("a.tif", "A", "", True),
    ("b.tif", "T", "-compress lzw", True), ("c.tif", "G", "-compress zip", True), ("a.gif", "L", "", True), ("a.ico", "T", "", True), ("a.ppm", "A", "", True), ("a.pam", "T", "", True), ("a.qoi", "T", "", True),
    ("a.webp", "T", "-define webp:lossless=true", True), ("deep.png", "A", "-resize 50% -depth 16", None),
    *[(f"q{q}.{e}", i, f"-quality {q}", False) for q in (30, 75, 92) for e in ("jpg", "webp") for i in ("A", "G")], ("p.jpg", "A", "-interlace plane -quality 80", False), ("s.jpg", "A", "-sampling-factor 2x1 -quality 80", False),
]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--reference", required=True)
    p.add_argument("--bloodmagick", required=True)
    p.add_argument("--fuzz", type=int, default=0)
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    ref, ours = os.path.abspath(a.reference), os.path.abspath(a.bloodmagick)
    bad = 0
    with tempfile.TemporaryDirectory() as d:
        suite.make_inputs(d)

        def run(prog, *args):
            return subprocess.run([prog, *args], cwd=d, capture_output=True, text=True, timeout=120)

        def pixels(prog, name):
            run(prog, name, "-depth", "16", "x.pam")
            v = suite.read_pam(d + "/x.pam")
            os.remove(d + "/x.pam")
            return v

        made = []
        for name, src, how in READ:
            opts = how.split()
            prefix = opts.pop() if opts and opts[-1].endswith(":") else ""
            r = run(ref, src + ".png", *opts, prefix + name)
            if r.returncode or not os.path.exists(f"{d}/{name}"):
                print(f"skip   {name}: the reference can't write it")
                continue
            made.append(name)
            g, worst, _ = suite.grade(pixels(ref, name), pixels(ours, name))
            if g != "exact":
                bad += 1
                print(f"READ   {name}: {g}, {worst / 257:.1f}")
        # Exact JPEG decode with -define jpeg:size (scaled IDCT) on an odd-sized 401x303 photo.
        run(ref, "A.png", "-resize", "401x303!", "-sampling-factor", "2x2", "-quality", "85", "scaled.jpg")
        for sz in ("200x150", "100x75", "50x38"):
            def scaled_pixels(prog, want):
                run(prog, "-define", f"jpeg:size={want}", "scaled.jpg", "-depth", "16", "x.pam")
                v = suite.read_pam(d + "/x.pam")
                os.remove(d + "/x.pam")
                return v
            g, worst, _ = suite.grade(scaled_pixels(ref, sz), scaled_pixels(ours, sz))
            if g != "exact":
                bad += 1
                print(f"READ   scaled.jpg (-define jpeg:size={sz}): {g}, {worst / 257:.1f}")
        for name, src, how, whole in WRITE:
            sides = []
            for prog in (ref, ours):
                r = run(prog, src + ".png", *how.split(), name)
                if r.returncode:
                    sides.append(None)
                    print(f"WRITE  {name}: {r.stderr.strip()[:100]}")
                    continue
                size = os.path.getsize(f"{d}/{name}")
                sides.append((pixels(ref, name), size))
            if None in sides:
                bad += sides[1] is None
                continue
            want = pixels(ref, src + ".png") if whole is not None else sides[0][0]
            g = suite.grade(want, sides[1][0])
            if whole is False:
                theirs = suite.grade(want, sides[0][0])[2]
                ok = g[2] <= theirs * 1.12 + 1e-4 and sides[1][1] <= sides[0][1] * 1.12 + 40
                note = f"error {g[2] * 100:.2f}% and {sides[1][1]} bytes, against {theirs * 100:.2f}% and {sides[0][1]}"
            else:
                ok, note = g[0] == "exact", f"{g[0]}, {g[1] / 257:.1f}"
            if not ok:
                bad += 1
                print(f"WRITE  {name} from {src}: {note}")
        print(f"{len(made)} files read and {len(WRITE)} written, {bad} wrong")

        # CMYK JPEG decode, encode, ICC conversion, and 4-channel operators.
        run(ref, "A.png", "-colorspace", "CMYK", "-quality", "92", "cmyk_raw.jpg")
        run(ref, "-size", "24x24", "xc:red", "rgb_ov.png")
        run(ref, "-size", "24x24", "xc:rgba(255,0,0,0.5)", "rgba_ov.png")
        def cmyk_raw_out(prog, args, ext=".tif"):
            out = f"{d}/cmyk_out{ext}"
            r = run(prog, *args, out)
            if r.returncode:
                return None, r.stderr.strip()
            cs = run(ref, out, "-format", "%[colorspace]", "info:").stdout.strip()
            fmt = "cmyk:-" if cs == "CMYK" else "rgb:-"
            b = subprocess.check_output([ref, out, "-depth", "8", fmt], cwd=d)
            os.remove(out)
            return (cs, b), ""
        for label, args, ext, tol in (
            ("cmyk_decode", ["cmyk_raw.jpg"], ".tif", 0),
            ("cmyk_draw", ["cmyk_raw.jpg", "-fill", "red", "-draw", "rectangle 8,8 28,28"], ".tif", 0),
            ("cmyk_extent", ["cmyk_raw.jpg", "-gravity", "center", "-background", "red", "-extent", "140x120"], ".tif", 0),
            ("cmyk_rotate", ["cmyk_raw.jpg", "-background", "white", "-rotate", "10"], ".tif", 0),
            ("cmyk_comp_rgb", ["cmyk_raw.jpg", "rgb_ov.png", "-composite"], ".tif", 0),
            ("cmyk_comp_rgba", ["cmyk_raw.jpg", "rgba_ov.png", "-composite"], ".tif", 0),
            ("cmyk_modulate", ["cmyk_raw.jpg", "-modulate", "110,120"], ".tif", 0),
            ("cmyk_sepia", ["cmyk_raw.jpg", "-sepia-tone", "80%"], ".tif", 1),
            ("cmyk_channel_k", ["cmyk_raw.jpg", "-channel", "K", "-negate", "+channel"], ".tif", 0),
            ("cmyk_encode_jpg", ["cmyk_raw.jpg", "-sampling-factor", "1x1", "-quality", "90"], ".jpg", 16),
        ):
            im_v, _ = cmyk_raw_out(ref, args, ext)
            bm_v, bm_e = cmyk_raw_out(ours, args, ext)
            if bm_v is None or im_v[0] != bm_v[0] or len(im_v[1]) != len(bm_v[1]):
                bad += 1
                print(f"CMYK   {label}: mismatch IM={im_v and im_v[0]} BM={bm_v and bm_v[0]} {bm_e}")
                continue
            worst = max(abs(x - y) for x, y in zip(im_v[1], bm_v[1]))
            if worst > tol:
                bad += 1
                print(f"CMYK   {label}: max diff {worst} > {tol}")

        # Cut-off / damaged JPEG recovery + warning + refusal before SOS.
        run(ref, "A.png", "-quality", "85", "rec_src.jpg")
        raw_jpg = open(f"{d}/rec_src.jpg", "rb").read()
        open(f"{d}/rec_cut.jpg", "wb").write(raw_jpg[: int(len(raw_jpg) * 0.7)])
        sos = raw_jpg.find(b"\xff\xda")
        open(f"{d}/rec_hdr.jpg", "wb").write(raw_jpg[:sos])
        rw = run(ours, "rec_cut.jpg", "rec_out.png")
        rq = run(ours, "-quiet", "rec_cut.jpg", "rec_out_q.png")
        rh = run(ours, "rec_hdr.jpg", "rec_hdr.png")
        if rw.returncode != 0 or "premature end of JPEG" not in rw.stderr:
            bad += 1
            print(f"RECOVER rec_cut.jpg: rc={rw.returncode} stderr={rw.stderr.strip()!r}")
        if rq.returncode != 0 or rq.stderr.strip() != "":
            bad += 1
            print(f"RECOVER -quiet rec_cut.jpg: rc={rq.returncode} stderr={rq.stderr.strip()!r}")
        if rh.returncode == 0:
            bad += 1
            print("RECOVER rec_hdr.jpg: expected refusal for header-only JPEG")

        rnd = random.Random(a.seed)
        seen = collections.Counter()
        for n in range(a.fuzz):
            name = rnd.choice(made)
            with open(f"{d}/{name}", "rb") as f:
                b = bytearray(f.read())
            for _ in range(rnd.choice((1, 2, 8, 30))):
                k = rnd.random()
                if k < 0.7:
                    b[rnd.randrange(min(len(b), rnd.choice((64, 400, 1 << 40))))] = rnd.choice((0, 255, rnd.randrange(256)))
                elif k < 0.85:
                    b = b[: rnd.randrange(1, len(b) + 1)]
                else:
                    i = rnd.randrange(len(b))
                    b[i:i] = bytes(rnd.randrange(256) for _ in range(rnd.randrange(9)))
            with open(d + "/damaged", "wb") as f:
                f.write(b)
            try:
                code = run(ours, "damaged", "-resize", "20x20", "x.png").returncode
            except subprocess.TimeoutExpired:
                code = "hang"
            seen[code] += 1
            if code not in (0, 1):
                bad += 1
                os.makedirs("build/reports/failures", exist_ok=True)
                keep = f"build/reports/failures/damaged-{a.seed}-{n}-{name}"
                with open(keep, "wb") as f:
                    f.write(b)
                print(f"FUZZ   {name}: {code}, kept as {keep}")
        if a.fuzz:
            print(f"{a.fuzz} damaged files: {seen[0]} read, {seen[1]} refused, {a.fuzz - seen[0] - seen[1]} crashed or hung")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
