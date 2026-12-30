"""Measure SVG compatibility and optionally require byte identity with an earlier run.

Use a checkout of linebender/resvg-test-suite at d8e0643. ImageMagick is
only used to measure RMSE in this test, never to render SVG.
"""
import argparse
import collections
import hashlib
import json
import pathlib
import re
import struct
import subprocess


def size(png):
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("renderer did not produce PNG")
    return struct.unpack(">II", png[16:24])


def measure(exe, reference, args):
    p = subprocess.run([exe, "-background", "none", *args, "png:-"],
                       timeout=15, capture_output=True)
    if p.returncode:
        if p.returncode < 0:
            raise RuntimeError(f"signal {-p.returncode} rendering {args}")
        message = p.stderr.decode(errors="replace")
        return {"result": "refused" if "isn't supported" in message else "error",
                "error": message.split(" '")[0].strip()}
    result = {"sha256": hashlib.sha256(p.stdout).hexdigest(), "result": "pass"}
    if reference:
        if size(p.stdout) != size(reference.read_bytes()):
            result["result"] = "size"
            return result
        diff = subprocess.run(["magick", "compare", "-metric", "RMSE",
                               str(reference), "png:-", "null:"],
                              input=p.stdout, capture_output=True, timeout=15)
        match = re.search(rb"\(([0-9.eE+-]+)\)", diff.stderr)
        if diff.returncode not in (0, 1) or not match:
            raise RuntimeError(diff.stderr)
        result["rmse"] = float(match[1])
        if result["rmse"] >= 0.02:
            result["result"] = "wrong"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable")
    parser.add_argument("suite", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    parser.add_argument("--identical", type=pathlib.Path)
    args = parser.parse_args()
    tests = args.suite / "tests"
    results = {}
    for group in sorted(tests.iterdir()):
        counts = collections.Counter()
        for svg in sorted(group.rglob("*.svg")):
            ref = svg.with_suffix(".png")
            width, height = size(ref.read_bytes())
            key = str(svg.relative_to(tests))
            case = measure(args.executable, ref, [
                "-define", f"svg:font-dir={args.suite / 'fonts'}",
                "-size", f"{width}x{height}", str(svg)])
            results[key] = case
            counts[case["result"]] += 1
        print(group.name, sum(counts.values()), dict(counts), flush=True)
    for font in sorted((args.suite / "fonts").glob("*.ttf")):
        for name, command in {
            "label": ["label:AV é"],
            "caption": ["-size", "80x60", "caption:AV é AV é"],
            "annotate": ["-size", "120x60", "xc:none", "-annotate", "+5+30", "AV é"],
            "draw": ["-size", "120x60", "xc:none", "-draw", "text 5,30 'AV é'"],
        }.items():
            results[f"{name}/{font.name}"] = measure(
                args.executable, None, ["-font", str(font), "-pointsize", "22", *command])
    args.output.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")
    if args.identical:
        original = json.loads(args.identical.read_text())
        if original != results:
            changes = [k for k in set(original) | set(results) if original.get(k) != results.get(k)]
            raise SystemExit(f"{len(changes)} differences, first ten {sorted(changes)[:10]}")
        print(f"{len(results)} identical results")


if __name__ == "__main__":
    main()
