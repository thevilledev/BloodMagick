#!/usr/bin/env python3
"""Time everyday commands on a 12-megapixel photo-like picture with both programs.

  python3 bench/speed.py --reference /path/to/magick --bloodmagick build/bloodmagick [--runs 7] [--json FILE]

With --baseline, use ImageMagick only to generate the inputs and time two
BloodMagick revisions on those same files. In that mode, exit nonzero if
any median exceeds the baseline by more than five percent.

Runs alternate between the programs, and the median counts. Two settings are timed: everything on
one core, and all cores with ImageMagick told to use as many threads as there are cores.
On macOS, where process affinity is unavailable, the first setting limits both
programs to one worker thread. The report identifies the scheduling mode.
"""
import argparse
import json
import os
import platform
import statistics
import subprocess
import tempfile
import time

CASES = """
big.jpg null:
big.png null:
big.jpg -resize 50% o.jpg
big.jpg -resize 1600x1200 -quality 80 o.jpg
big.jpg -thumbnail 200x200 o.jpg
big.jpg -resize 1600x o.webp
big.jpg -quality 85 o.jpg
big.jpg -quality 80 o.webp
big.jpg o.png
big.png -resize 50% o.png
big.png -resize 25% o.png
big.jpg -resize 800x600^ -gravity center -extent 800x600 o.jpg
big.jpg -auto-orient -strip -resize 1200x1200> -unsharp 0x0.75 -quality 82 o.jpg
big.jpg -blur 0x5 ppm:/dev/null
big.jpg -unsharp 0x1 ppm:/dev/null
big.jpg -colorspace Gray ppm:/dev/null
big.jpg -modulate 110,120 ppm:/dev/null
big.jpg -level 5%,95%,1.2 ppm:/dev/null
big.jpg -negate ppm:/dev/null
big.jpg -rotate 90 ppm:/dev/null
big.jpg -rotate 10 ppm:/dev/null
big.jpg -crop 2000x2000+500+500 +repage ppm:/dev/null
big.jpg small.png -gravity southeast -composite ppm:/dev/null
big.jpg -resize 25% -colors 64 o.gif
small.png -resize 50% o.png
small.png o.jpg
"""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--reference", required=True)
    p.add_argument("--bloodmagick", required=True)
    p.add_argument("--baseline", help="earlier BloodMagick executable for regression testing")
    p.add_argument("--runs", type=int, default=7)
    p.add_argument("--json")
    a = p.parse_args()
    ref, ours = os.path.abspath(a.reference), os.path.abspath(a.bloodmagick)
    affinity = None if platform.system() == "Darwin" else sorted(os.sched_getaffinity(0))
    cores = len(affinity) if affinity else os.cpu_count() or 1
    single = "one core" if affinity else "one thread (no affinity)"
    rows = []
    with tempfile.TemporaryDirectory() as d:
        # Soft detail at several sizes with a little grain: closer to a photo than plain noise.
        subprocess.run([ref, "-size", "4000x3000", "plasma:tomato-steelblue", "-seed", "5", "(", "-size", "500x375", "plasma:fractal", "-resize", "4000x3000!", ")",
                        "-evaluate-sequence", "mean", "-attenuate", "0.15", "+noise", "gaussian", "-depth", "8", "big.png"], cwd=d, check=True)
        subprocess.run([ref, "big.png", "-quality", "90", "big.jpg"], cwd=d, check=True)
        subprocess.run([ref, "big.png", "-resize", "240x180!", "small.png"], cwd=d, check=True)
        sizes = {f: os.path.getsize(f"{d}/{f}") for f in ("big.png", "big.jpg", "small.png")}

        key_ms = "baseline_ms" if a.baseline else "imagemagick_ms"
        label = "baseline" if a.baseline else "IM"
        if a.baseline:
            ref = os.path.abspath(a.baseline)
        regressions = []

        def once(prog, args, one):
            env = {**os.environ, "MAGICK_THREAD_LIMIT": "1" if one else str(cores)}
            if one and not affinity:
                env["BLOOD_THREADS"] = "1"
            cmd = (["taskset", "-c", str(affinity[0])] if one and affinity else []) + [prog, *args]
            t = time.perf_counter()
            subprocess.run(cmd, cwd=d, env=env, check=True, stdout=subprocess.DEVNULL)
            return (time.perf_counter() - t) * 1000

        print(f"{single:>28} {'all ' + str(cores) + ' cores':>26}")
        print(f"{label:>8} {'blood':>8} {'':>9} {label:>8} {'blood':>8}")
        for line in CASES.strip().splitlines():
            row = {"command": line}
            for one in (True, False):
                t = {ref: [], ours: []}
                for n in range(a.runs + 1):
                    for prog in ((ref, ours) if n % 2 else (ours, ref)):
                        ms = once(prog, line.split(), one)
                        if n:
                            t[prog].append(ms)
                key = "one" if one else "all"
                before = statistics.median(t[ref])
                after = statistics.median(t[ours])
                row[key] = {key_ms: round(before, 1), "bloodmagick_ms": round(after, 1)}
                row[key]["ratio"] = round(row[key][key_ms] / row[key]["bloodmagick_ms"], 2)
                if a.baseline and after > before * 1.05:
                    regressions.append(f"{key} {line}: {before:.2f} to {after:.2f} ms")
            rows.append(row)
            o, m = row["one"], row["all"]
            print(f"{o[key_ms]:8.0f} {o['bloodmagick_ms']:8.0f} {o['ratio']:7.2f}x  {m[key_ms]:8.0f} {m['bloodmagick_ms']:8.0f} {m['ratio']:7.2f}x  {line}", flush=True)
        for key in ("one", "all"):
            r = [x[key]["ratio"] for x in rows]
            print(f"{key}: median {statistics.median(r):.2f}x, from {min(r):.2f}x to {max(r):.2f}x")
        if a.json:
            cpu = platform.machine()
            if affinity:
                with open("/proc/cpuinfo") as f:
                    cpu = next((l.split(":")[1].strip() for l in f if l.startswith("model name")), cpu)
            version = ref if a.baseline else subprocess.run([ref, "-version"], capture_output=True, text=True).stdout.splitlines()[0]
            with open(a.json, "w") as f:
                json.dump({"cpu": cpu, "cores": cores, "single": single, "runs": a.runs, "reference": version, "inputs": sizes, "cases": rows}, f, indent=1)
        if regressions:
            raise SystemExit("Over 5% slower:\n" + "\n".join(regressions))


if __name__ == "__main__":
    main()
