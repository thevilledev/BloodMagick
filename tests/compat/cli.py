#!/usr/bin/env python3
"""Compare what the two programs print, which files they write, and how they exit.

  python3 tests/compat/cli.py --reference /path/to/magick --bloodmagick build/bloodmagick

Each line below is a shell command run in a fresh copy of the same folder with each program as
`magick`. The output, exit code and list of files must match.
"""
import argparse
import ctypes
import ctypes.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import suite  # noqa: E402

CASES = r"""
magick identify A.png
magick identify A.png T.png G.png L.png
magick identify a.jpg
magick identify a.gif
magick identify an.gif
magick identify a.bmp a.tif a.webp g.jpg
magick identify -format '%w %h\n' A.png
magick identify -format '%wx%h' A.png
magick identify -format '%m %f %e %t %d %b %z %C %Q\n' a.jpg
magick identify -format '%[width] %[height] %[channels] %[colorspace] %[bit-depth] %[type] %[extension] %[basename]\n' A.png
magick identify -format '%[channels] %[colorspace] %[type] %r\n' G.png
magick identify -format '%[channels] %A %[opaque]\n' T.png
magick identify -format '%n %s %p %T\n' an.gif
magick identify -format '%[fx:w/2] %[fx:mean] %[fx:maxima] %[fx:w>h?1:0]\n' A.png
magick identify -format '%[mean] %[standard-deviation] %[min] %[max] %[kurtosis] %[skewness] %[entropy]\n' A.png
magick identify -format '%[mean]\n' G.png
magick identify -format '%k %@ %O %g %x %y %U\n' L.png
magick identify -format '%[pixel:u.p{10,10}] %[pixel:p{0,0}] %[hex:p{10,10}]\n' A.png
magick identify -format '%[orientation]\n' a.jpg
magick identify -format '%#\n' A.png
magick identify -ping -format '%w %h\n' A.png
magick identify missing.png
magick identify notimage.txt
magick identify A.png missing.png
magick A.png -format '%w-%h' info:
magick A.png -format '%w-%h\n' -write info: null:
magick A.png -resize 50% -print '%wx%h\n' null:
magick A.png -crop 3x2+0+0 +repage txt:-
magick T.png -crop 2x2+5+40 +repage txt:-
magick G.png -crop 2x2+5+40 +repage txt:-
magick A.png -crop 2x1+0+0 +repage -depth 16 txt:
magick L.png -format %c histogram:info:-
magick L.png -format %c -depth 8 histogram:info:
magick L.png -unique-colors txt:
magick A.png -resize 1x1 txt:-
magick A.png -crop 40x40 t_%d.png; ls
magick A.png -crop 60x50 t.png; ls
magick A.png -crop 60x50 +repage t_%02d.png; ls
magick A.png B.png t.gif; magick identify t.gif
magick A.png B.png +adjoin t.gif; ls
magick an.gif f.png; ls
magick 'an.gif[0]' f.png; ls; magick identify f.png
magick 'an.gif[1-2]' f.png; ls
magick 'A.png[50x50]' f.png; magick identify f.png
magick 'A.png[30x20+5+5]' f.png; magick identify f.png
magick A.png png:out; magick identify out
magick A.png PNG8:o.png; magick identify -format '%[type] %z\n' o.png
magick A.png PNG24:o.png; magick identify -format '%[type] %z %[channels]\n' o.png
magick A.png PNG32:o.png; magick identify -format '%z %[channels]\n' o.png
magick G.png PNG24:o.png; magick identify -format '%z\n' o.png
magick A.png -quality 85 o.jpg; magick identify -format '%Q %m %[jpeg:sampling-factor]\n' o.jpg
magick A.png o.jpg; magick identify -format '%Q %[jpeg:sampling-factor]\n' o.jpg
magick A.png -sampling-factor 4:2:0 -quality 70 o.jpg; magick identify -format '%Q %[jpeg:sampling-factor]\n' o.jpg
magick A.png -interlace Plane o.jpg; magick identify -format '%[interlace]\n' o.jpg
magick A.png -density 150 -units PixelsPerInch o.jpg; magick identify -format '%x %y %U\n' o.jpg
magick A.png -density 300 o.png; magick identify -format '%x %y %U\n' o.png
magick A.png -strip o.png; magick identify -verbose o.png | grep -c 'Geometry: 120x100'
magick A.png -depth 16 o.png; magick identify o.png
magick A.png -colors 8 o.png; magick identify -format '%z %k\n' o.png | cut -d' ' -f1
magick A.png -set comment hello -format '%c' info:
magick A.png -set label 'my label' -format '%l' info:
magick A.png -set 'my:key' value -format '%[my:key]' info:
magick A.png -label '%wx%h' -format '%l' info:
magick A.png T.png -format '%f %s %p %n\n' info:
magick A.png B.png -format '%wx%h ' -write info: -append -format '%wx%h' info:
magick A.png ( B.png -resize 10x10 ) -format '%wx%h ' info:
magick A.png B.png G.png -delete 1 -format '%f ' info:
magick A.png B.png G.png -delete 0,2 -format '%f ' info:
magick A.png B.png G.png -delete 0--2 -format '%f ' info:
magick A.png B.png G.png -swap 0,2 -format '%f ' info:
magick A.png B.png G.png -reverse -format '%f ' info:
magick A.png B.png G.png -insert 1 -format '%f ' info:
magick A.png B.png -clone 0 -format '%f ' info:
magick A.png B.png G.png -duplicate 2 -format '%f ' info:
magick A.png B.png +clone -format '%f ' info:
magick compare -metric RMSE A.png A.png null:; echo " $?"
magick compare -metric RMSE A.png A2.png null:; echo " $?"
magick compare -metric AE A.png A2.png null:; echo " $?"
magick compare -metric AE -fuzz 5% A.png A2.png null:; echo " $?"
magick compare -metric MAE A.png A2.png null:; echo " $?"
magick compare -metric MSE A.png A2.png null:; echo " $?"
magick compare -metric PAE A.png A2.png null:; echo " $?"
magick compare -metric PSNR A.png A2.png null:; echo " $?"
magick compare -metric NCC A.png A2.png null:; echo " $?"
magick compare -metric SSIM A.png A2.png null:; echo " $?"
magick compare -metric DSSIM A.png A2.png null:; echo " $?"
magick compare -metric RMSE A.png B.png null: 2>/dev/null; echo " $?"
magick compare A.png A2.png d.png; echo $?; magick identify -format '%wx%h' d.png
magick A.png A2.png -metric RMSE -compare -format '%[distortion]' info:
magick mogrify -resize 50% A.png B.png; magick identify -format '%f %wx%h\n' A.png B.png
magick mogrify -format jpg A.png B.png; ls
magick mogrify -path out -resize 20x20 A.png; ls out; magick identify -format '%wx%h' out/A.png
magick mogrify -path out -format gif *.png; ls out
magick mogrify -resize 10x10 missing.png; echo $?
magick composite -gravity center T.png A.png o.png; magick identify -format '%wx%h' o.png
magick composite -dissolve 50 B.png A.png o.png; magick identify -format '%wx%h' o.png
magick montage A.png B.png G.png -geometry +2+2 o.png; magick identify -format '%wx%h' o.png
magick montage A.png B.png G.png T.png -tile 2x2 -geometry 50x50+5+5 o.png; magick identify -format '%wx%h' o.png
magick montage A.png B.png G.png -tile x1 -geometry 64x64+0+0 -background none o.png; magick identify -format '%wx%h' o.png
magick montage A.png B.png G.png T.png L.png -tile 2x2 -geometry 50x50+5+5 o.png; ls o*
magick A.png -resize 50% - | magick identify -format '%m %wx%h' -
cat A.png | magick - -resize 25% jpg:- | magick identify -format '%m %wx%h' -
cat A.png | magick png:- -resize 25% png:- | magick identify -format '%m %wx%h' -
magick -size 10x10 xc:red -bogus o.png; echo $?; ls
magick A.png -resize; echo $?
magick A.png -resize abc o.png; echo $?
magick missing.png o.png; echo $?; ls
magick A.png nodir/o.png; echo $?
magick A.png -fill notacolor -draw 'point 1,1' o.png; echo $?
magick ( A.png o.png; echo $?
magick convert A.png -resize 10x10 o.png 2>/dev/null; magick identify -format '%wx%h' o.png
magick A.png -crop 10x10+500+500 o.png; echo $?
magick -size 3x2 xc:red -depth 8 rgb:- | od -An -tx1
magick -size 3x2 xc:red -depth 8 gray:- | od -An -tx1
magick -size 2x2 xc:red ppm:- | od -An -tx1
magick -size 4x4 -depth 8 rgb:raw.rgb o.png; magick identify -format '%wx%h' o.png
magick A.png -resize 50% -format '%[fx:w]x%[fx:h]' info:
magick A.png -set filename:d '%wx%h' 'o_%[filename:d].png'; ls
magick A.png -gravity center -crop 1:1 -format '%wx%h%O' info:
magick a.jpg -auto-orient -format '%wx%h %[orientation]' info:
magick rot.jpg -auto-orient -format '%wx%h %[orientation]' info:
magick an.gif -coalesce -format '%wx%h%O %T\n' info:
magick an.gif -layers optimize -format '%n\n' info:
magick -delay 20 -loop 0 A.png A2.png o.gif; magick identify -format '%T %[scene] %wx%h\n' o.gif
magick L.png -trim o.png; magick identify -format '%g' o.png
magick L.png -trim -format '%@ %wx%h%O' info:
magick -size 20x20 canvas:none -format '%[pixel:u]' info:
magick xc:'#ff8800' -format '%[pixel:u] %[hex:u]' info:
magick xc:orange -format '%[pixel:u.p{0,0}]' info:
magick xc:orange -colorspace HSL -format '%[pixel:u.p{0,0}]' info:
magick xc:orange -colorspace Lab -format '%[pixel:u]' info:
magick xc:orange -colorspace RGB txt:-
magick xc:black -format '%[pixel:u]' info:
magick xc:gray50 -format '%[pixel:u]' info:
magick A.png -comment hi -format '%c' info:
magick -comment hi A.png -format '%c' info:
magick -label '%wx%h' A.png -format '%l' info:
magick A.png -delete 0 null:; echo $?
magick A.png B.png G.png -delete 0 s.png; ls
magick A.png -resize 50% -depth 16 o.png; magick identify o.png
magick xc:red -format '%[fx:1234567] %[fx:4000*3000] %[fx:0.00001234] %[fx:999999.9]' info:
magick A.png -blur q o.png; echo $?
magick A.png -level zz o.png; echo $?
magick xc:red xc:blue -append -format '%k %wx%h' info:
magick A.png -format '%[fx:int(w/3)],%[fx:ceil(h/7)],%[fx:floor(2.7)],%[fx:round(2.5)],%[fx:min(w,h)],%[fx:pi],%[fx:sqrt(2)]' info:
"""


# Differences on purpose, or too small to matter.
KNOWN = {
    r"magick identify -format '%[channels] %[colorspace] %[type] %r\n' G.png": "ImageMagick counts the palette index as a channel",
    'magick compare -metric SSIM A.png A2.png null:; echo " $?"': "agrees to about three digits",
    'magick compare -metric DSSIM A.png A2.png null:; echo " $?"': "agrees to about three digits",
    "magick -size 10x10 xc:red -bogus o.png; echo $?; ls": "exit code 1 rather than 11",
    "magick xc:orange -colorspace Lab -format '%[pixel:u]' info:": "differs in the fifth digit",
}


def prepare(d, ref):
    suite.make_inputs(d)
    run = lambda *a: subprocess.run([ref, *a], cwd=d, check=True)
    run("A.png", "-quality", "90", "a.jpg")
    run("G.png", "g.jpg")
    run("L.png", "a.gif")
    run("L.png", "a.bmp")
    run("L.png", "a.tif")
    run("L.png", "a.webp")
    run("A.png", "-orient", "RightTop", "rot.jpg")
    run("A.png", "-fill", "red", "-draw", "rectangle 10,10 40,30", "A2.png")
    run("-size", "40x30", "-delay", "10", "xc:red", "xc:green", "xc:blue", "-loop", "0", "an.gif")
    with open(d + "/notimage.txt", "w") as f:
        f.write("hello\n")
    with open(d + "/raw.rgb", "wb") as f:
        f.write(bytes(range(48)))
    os.mkdir(d + "/out")


def tidy(text):
    text = re.sub(r"[0-9.]+u [0-9:.]+", "TIME", text)
    text = re.sub(r"\b\d+(\.\d+)?[KM]?i?B\b", "SIZE", text)
    # Messages differ in wording: keep the tool's name out and note only that something was said.
    lines = []
    for line in text.splitlines():
        if re.match(r"^\w+: .*( @ |: No such|unable|invalid|unrecog|no images|isn't|requires|unbalanced|not |no decode|no encode|geometry does)", line):
            line = "MESSAGE"
        if not lines or line != "MESSAGE" or lines[-1] != "MESSAGE":
            lines.append(line)
    return "\n".join(lines)


def numbers_close(a, b):
    """Equal apart from numbers that differ in the fifth digit or beyond."""
    pat = r"-?\d+\.\d+(?:e[-+]?\d+)?|-?\d+"
    if re.sub(pat, "#", a) != re.sub(pat, "#", b):
        return False
    return all(abs(float(x) - float(y)) <= 2e-4 * max(abs(float(x)), abs(float(y)), 1e-3 if "." in x else 0) for x, y in zip(re.findall(pat, a), re.findall(pat, b)))


def check_resource_limits(prog, base_dir):
    """Verify -limit, MAGICK_*_LIMIT, policy.xml, and -list resource/policy."""
    bad = 0

    def run_bm(args, env_extra=None):
        env = {k: v for k, v in os.environ.items() if not k.startswith("MAGICK_")}
        if env_extra:
            env.update(env_extra)
        return subprocess.run([prog, *args], cwd=base_dir, env=env, capture_output=True, text=True, timeout=30)

    def expect(name, cond, detail=""):
        nonlocal bad
        if not cond:
            bad += 1
            print(f"--- limit test FAILED: {name}\n  {detail}")

    # 1. Width / height limits on read (A.png is 120x100)
    r = run_bm(["-limit", "width", "50", "A.png", "null:"])
    expect("width limit on read", r.returncode == 1, f"rc={r.returncode} err={r.stderr.strip()}")
    r = run_bm(["-limit", "height", "50", "A.png", "null:"])
    expect("height limit on read", r.returncode == 1, f"rc={r.returncode} err={r.stderr.strip()}")

    # 2. -resize over the limit fails
    r = run_bm(["-limit", "width", "150", "A.png", "-resize", "200x100!", "null:"])
    expect("resize over width limit", r.returncode == 1, f"rc={r.returncode} err={r.stderr.strip()}")

    # 3. list-length on 3-frame an.gif fails at 2, succeeds at 3
    r = run_bm(["-limit", "list-length", "2", "an.gif", "null:"])
    expect("list-length 2 rejects 3-frame gif", r.returncode == 1, f"rc={r.returncode} err={r.stderr.strip()}")
    r = run_bm(["-limit", "list-length", "3", "an.gif", "null:"])
    expect("list-length 3 accepts 3-frame gif", r.returncode == 0, f"rc={r.returncode} err={r.stderr.strip()}")

    # 4. policy.xml precedence: env/CLI above policy -> policy wins; env below policy -> env wins
    with tempfile.TemporaryDirectory() as pdir:
        pol = os.path.join(pdir, "policy.xml")
        with open(pol, "w") as f:
            f.write(
                '<policymap>\n'
                '  <policy domain="resource" name="width" value="100"/>\n'
                '  <policy domain="coder" rights="none" pattern="JPEG"/>\n'
                '  <policy domain="path" rights="none" pattern="*forbidden*"/>\n'
                '</policymap>\n'
            )
        # CLI tries to raise width to 500 -> policy 100 wins -> A.png (120px) fails
        r = run_bm(["-limit", "width", "500", "A.png", "null:"], {"MAGICK_CONFIGURE_PATH": pdir})
        expect("policy wins over higher -limit", r.returncode == 1, f"rc={r.returncode} err={r.stderr.strip()}")
        # Env tries to raise width to 500 -> policy 100 wins -> A.png fails
        r = run_bm(["A.png", "null:"], {"MAGICK_CONFIGURE_PATH": pdir, "MAGICK_WIDTH_LIMIT": "500"})
        expect("policy wins over higher env", r.returncode == 1, f"rc={r.returncode} err={r.stderr.strip()}")
        # Env lowers width to 30 -> lower wins -> an.gif (40x30) fails
        r = run_bm(["an.gif", "null:"], {"MAGICK_CONFIGURE_PATH": pdir, "MAGICK_WIDTH_LIMIT": "30"})
        expect("lower env wins over policy", r.returncode == 1, f"rc={r.returncode} err={r.stderr.strip()}")
        # Coder domain blocks JPEG read
        r = run_bm(["a.jpg", "null:"], {"MAGICK_CONFIGURE_PATH": pdir})
        expect("policy coder blocks JPEG", r.returncode == 1 and "policy" in r.stderr.lower(), f"rc={r.returncode} err={r.stderr.strip()}")
        # Path domain blocks forbidden path
        forb = os.path.join(pdir, "forbidden.png")
        shutil.copyfile(os.path.join(base_dir, "A.png"), forb)
        r = run_bm([forb, "null:"], {"MAGICK_CONFIGURE_PATH": pdir})
        expect("policy path blocks forbidden", r.returncode == 1 and "policy" in r.stderr.lower(), f"rc={r.returncode} err={r.stderr.strip()}")
        # -list resource and -list policy
        r = run_bm(["-list", "resource"], {"MAGICK_CONFIGURE_PATH": pdir})
        expect("-list resource prints limits", r.returncode == 0 and "Width: 100P" in r.stdout, f"rc={r.returncode} out={r.stdout[:200]}")
        r = run_bm(["-list", "policy"], {"MAGICK_CONFIGURE_PATH": pdir})
        expect("-list policy prints loaded path", r.returncode == 0 and pol in r.stdout, f"rc={r.returncode} out={r.stdout[:200]}")

        # Malformed policy.xml must fail, never be ignored
        with open(pol, "w") as f:
            f.write("<policymap><policy domain=\"resource\"</policymap>")
        r = run_bm(["A.png", "null:"], {"MAGICK_CONFIGURE_PATH": pdir})
        expect("malformed policy.xml fails", r.returncode == 1 and "malformed" in r.stderr.lower(), f"rc={r.returncode} err={r.stderr.strip()}")

        # Unreadable policy.xml must fail (if not running as root)
        if os.geteuid() != 0:
            with open(pol, "w") as f:
                f.write("<policymap/>")
            os.chmod(pol, 0o000)
            try:
                r = run_bm(["A.png", "null:"], {"MAGICK_CONFIGURE_PATH": pdir})
                expect("unreadable policy.xml fails", r.returncode == 1, f"rc={r.returncode} err={r.stderr.strip()}")
            finally:
                os.chmod(pol, 0o644)

        # Synthetic 30000x30000 PNG fails header check immediately
        huge_png = os.path.join(pdir, "huge.png")
        with open(huge_png, "wb") as f:
            f.write(
                b"\x89PNG\r\n\x1a\n"
                b"\x00\x00\x00\x0dIHDR"
                b"\x00\x00\x75\x30\x00\x00\x75\x30\x08\x02\x00\x00\x00"
                b"\x00\x00\x00\x00"
            )
        r = run_bm(["-limit", "memory", "64MiB", huge_png, "null:"])
        expect("30000x30000 PNG rejected before allocation", r.returncode == 1, f"rc={r.returncode} err={r.stderr.strip()}")

    # 5. Live memory covers +clone; memory + map is the RAM ceiling
    # A.png is 120x100 RGB = 120*100*3*4 = 144000 bytes; +clone = 288000 bytes
    r = run_bm(["-limit", "memory", "200000", "A.png", "+clone", "null:"])
    expect("memory limit catches +clone", r.returncode == 1, f"rc={r.returncode} err={r.stderr.strip()}")
    r = run_bm(["-limit", "memory", "200000", "-limit", "map", "200000", "A.png", "+clone", "null:"])
    expect("memory+map ceiling allows +clone", r.returncode == 0, f"rc={r.returncode} err={r.stderr.strip()}")

    # 6. -limit thread reported unsupported
    r = run_bm(["-limit", "thread", "2", "A.png", "null:"])
    expect("-limit thread reported unsupported", r.returncode == 1 and "thread" in r.stderr.lower(), f"rc={r.returncode} err={r.stderr.strip()}")

    # 7. -limit time enforced between operators
    r = run_bm(["-limit", "time", "0", "A.png", "-blur", "0x2", "null:"])
    expect("-limit time 0 aborts", r.returncode == 1 and "time" in r.stderr.lower(), f"rc={r.returncode} err={r.stderr.strip()}")

    return bad


def check_paths(prog, reference, root):
    base = Path(root)
    private = base / "private"
    private.mkdir()
    shutil.copy(base / "A.png", private / "in.png")
    (base / "alias.png").symlink_to("private/in.png")
    (base / "draw").write_text("rectangle 1,1 5,5\n")
    (base / "list").write_text("A.png\n")
    font = subprocess.check_output(["fc-match", "-f", "%{file}", "DejaVu Sans"], text=True)
    shutil.copy(font, base / "f.ttf")
    cms = ctypes.CDLL(ctypes.util.find_library("lcms2"))
    cms.cmsCreate_sRGBProfile.restype = ctypes.c_void_p
    profile = ctypes.c_void_p(cms.cmsCreate_sRGBProfile())
    assert cms.cmsSaveProfileToFile(profile, os.fsencode(base / "s.icc"))
    cms.cmsCloseProfile(profile)
    cases = [
        ("@*", ["-font", "./f.ttf", "label:@notimage.txt"]),
        ("@*", ["-size", "100x40", "-font", "./f.ttf", "caption:@notimage.txt"]),
        ("@*", ["A.png", "-draw", "@draw"]),
        ("*draw", ["A.png", "-draw", "@draw"]),
        ("@*", ["A.png", "-font", "./f.ttf", "-annotate", "+5+30", "@notimage.txt"]),
        ("*in.png", ["A.png", "-draw", "image over 0,0 0,0 'private/in.png'"]),
        ("*.ttf", ["-font", "./f.ttf", "label:Hello"]),
        ("*.ttf", ["A.png", "-draw", "font './f.ttf' text 5,30 'Hello'"]),
        ("*.icc", ["A.png", "-profile", "s.icc"]),
        (f"{private}/*", ["private/in.png"]),
        (f"{private}/*", ["alias.png"]),
        (f"{base}/out/*", ["A.png"]),
        ("@*", ["@list"]),
    ]
    failures = 0
    env = {**os.environ, "MAGICK_CONFIGURE_PATH": root}
    policy = base / "policy.xml"
    for pattern, args in cases:
        for deny in (True, False):
            policy.write_text(f'<policymap><policy domain="path" rights="none" pattern="{pattern if deny else "unrelated"}"/></policymap>')
            for tool in (reference, prog):
                dest = base / "out/test.png"
                dest.unlink(missing_ok=True)
                r = subprocess.run([tool, *args, "out/test.png"], cwd=root, env=env,
                                   capture_output=True, text=True, timeout=20)
                # IM rejects denied lists as "no decode delegate" instead of a policy error.
                message = "no decode delegate" if tool == reference and args == ["@list"] else "not authorized"
                ok = (r.returncode == 1 and not dest.exists() and message in r.stderr
                      if deny else r.returncode == 0 and dest.exists())
                if not ok:
                    print("path policy:", tool, pattern, args, deny, r.returncode, dest.exists(), r.stderr[:250])
                    failures += 1
    policy.write_text(f'<policymap><policy domain="path" rights="none" pattern="{private}/*"/></policymap>')
    for args in (["mogrify", "-path", "out", "alias.png"], ["montage", "alias.png", "out/tool.png"],
                 ["composite", "alias.png", "A.png", "out/tool.png"], ["compare", "A.png", "alias.png", "out/tool.png"],
                 ["identify", "alias.png"]):
        r = subprocess.run([prog, *args], cwd=root, env=env, capture_output=True, text=True, timeout=20)
        if r.returncode != 1 or "not authorized" not in r.stderr or any((base / "out" / f).exists() for f in ("alias.png", "tool.png")):
            print("path policy:", args, r.stderr)
            failures += 1
    for deny, allow, name, expected in [
        ("alias.png", str(private / "in.png"), "alias.png", 1),
        (str(private / "in.png"), "alias.png", "alias.png", 1),
        ("*", "A.png", "A.png", 0),
        ("*", str(base / "A.png"), "A.png", 0),
    ]:
        policy.write_text(f'<policymap><policy domain="path" rights="none" pattern="{deny}"/>'
                          f'<policy domain="path" rights="read" pattern="{allow}"/></policymap>')
        r = subprocess.run([prog, name, "null:"], cwd=root, env=env, capture_output=True, text=True, timeout=20)
        if r.returncode != expected or (expected and "not authorized" not in r.stderr):
            print("path allowlist:", deny, allow, name, r.stderr)
            failures += 1
    policy.write_text('<policymap><policy domain="path" rights="none" pattern="@*"/></policymap>')
    r = subprocess.run([prog, "A.png", "-annotate", "+5+30", "@example", "null:"],
                       cwd=root, env=env, capture_output=True, text=True, timeout=20)
    if r.returncode != 1 or "not authorized" not in r.stderr:
        print("denied @ argument leaked file existence:", r.stderr)
        failures += 1
    policy.unlink()
    for tool in (reference, prog):
        r = subprocess.run([tool, "A.png", "-font", "./f.ttf", "-annotate", "+5+30", "@example", "null:"],
                           cwd=root, env=env, capture_output=True, timeout=20)
        if r.returncode:
            print("literal handle:", tool, r.stderr)
            failures += 1
    for text, name in (("@notimage.txt", "indirect"), ("hello", "literal")):
        subprocess.run([prog, "A.png", "-font", "./f.ttf", "-annotate", "+5+30", text, name + ".rgba"],
                       cwd=root, env=env, check=True, timeout=20)
    if (base / "indirect.rgba").read_bytes() != (base / "literal.rgba").read_bytes():
        print("annotation did not use file contents")
        failures += 1
    print(f"Path policy: {len(cases)} denied/allowed pairs, 5 tools, annotation: {failures} failures")
    return failures


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--reference", required=True)
    p.add_argument("--bloodmagick", required=True)
    p.add_argument("--only", default="")
    a = p.parse_args()
    good = bad = known = 0
    with tempfile.TemporaryDirectory() as top:
        os.mkdir(top + "/base")
        prepare(top + "/base", os.path.abspath(a.reference))
        for case in CASES.strip().splitlines():
            if a.only not in case:
                continue
            seen = []
            for who, prog in (("ref", a.reference), ("our", a.bloodmagick)):
                d = f"{top}/{who}"
                shutil.rmtree(d, ignore_errors=True)
                shutil.copytree(top + "/base", d)
                os.makedirs(f"{top}/{who}-bin", exist_ok=True)
                link = f"{top}/{who}-bin/magick"
                if not os.path.exists(link):
                    os.symlink(os.path.abspath(prog), link)
                sh = re.sub(r"(?<= )([()])(?= )", r"\\\1", case)
                r = subprocess.run(["bash", "-c", sh], cwd=d, env={**os.environ, "PATH": f"{top}/{who}-bin:" + os.environ["PATH"]},
                                   capture_output=True, timeout=120)
                seen.append((tidy((r.stdout + b"\n" + r.stderr).decode(errors="replace")), r.returncode))
            if seen[0][1] == seen[1][1] and numbers_close(seen[0][0], seen[1][0]):
                good += 1
            elif case in KNOWN:
                known += 1
            else:
                bad += 1
                print(f"--- {case}\n  reference ({seen[0][1]}): {seen[0][0].strip()[:700]}\n  ours ({seen[1][1]}): {seen[1][0].strip()[:700]}")
        if not a.only or "limit" in a.only:
            bad += check_resource_limits(os.path.abspath(a.bloodmagick), top + "/base")
        if not a.only or "policy" in a.only:
            bad += check_paths(os.path.abspath(a.bloodmagick), os.path.abspath(a.reference), top + "/base")
    print(f"\n{good} of {good + bad + known} commands behave alike, {known} differ in known ways, {bad} otherwise")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
