"""Mutate and truncate the pinned resvg corpus and the caller's fonts."""
import argparse
import collections
from pathlib import Path
import random
import subprocess
import tempfile


def mutate(data, rng, cut):
    if cut:
        return data[:rng.randrange(len(data))]
    out = bytearray(data)
    for _ in range(rng.randint(1, 8)):
        out[rng.randrange(len(out))] ^= 1 << rng.randrange(8)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("suite", type=Path)
    parser.add_argument("--cff", type=Path, help="additional OpenType/CFF seed")
    parser.add_argument("--count", type=int, default=2000)
    args = parser.parse_args()
    rng = random.Random(127)
    inputs = {"svg": sorted((args.suite / "tests").rglob("*.svg")),
              "ttf": sorted((args.suite / "fonts").glob("*.ttf"))}
    inputs["layout"] = [args.suite / "fonts" / name for name in (
        "Amiri-Regular.ttf", "NotoSansDevanagari-Regular.ttf",
        "NotoColorEmoji.ttf", "MPLUS1p-Regular.ttf")]
    if args.cff:
        inputs["otf"] = [args.cff]
    with tempfile.TemporaryDirectory() as directory:
        for ext, seeds in inputs.items():
            results = collections.Counter()
            tmp = Path(directory) / ("layout.ttf" if ext == "layout" else f"case.{ext}")
            for i in range(args.count):
                seed = rng.choice(seeds)
                tmp.write_bytes(mutate(seed.read_bytes(), rng, i % 2 == 0))
                cmd = [args.executable.resolve(), "-limit", "time", "2", "-size", "64x64"]
                if ext == "layout":
                    sample = {"Amiri-Regular": "سلام بَب", "NotoSansDevanagari-Regular": "नमस्ते कि",
                              "NotoColorEmoji": "😀🏳️‍🌈", "MPLUS1p-Regular": "「日本」"}[seed.stem]
                    mode = "tb" if seed.stem.startswith("MPLUS") else "lr"
                    doc = (f'<svg width="64" height="64"><text x="10" y="20" '
                           f'font-family="Layout" writing-mode="{mode}">{sample}</text></svg>')
                    source = Path(directory) / "layout.svg"
                    source.write_text(doc)
                    cmd += ["-define", f"svg:font-dir={directory}", source]
                elif ext == "svg":
                    cmd += ["-define", f"svg:font-dir={args.suite / 'fonts'}", tmp]
                else:
                    cmd += ["-font", tmp, "label:AVé"]
                try:
                    p = subprocess.run([*cmd, "null:"], capture_output=True, timeout=5)
                except subprocess.TimeoutExpired as e:
                    raise RuntimeError(f"timeout {ext} #{i} from {seed}") from e
                if p.returncode not in (0, 1) or (p.returncode and b"bloodmagick:" not in p.stderr):
                    raise RuntimeError((ext, i, str(seed), p.returncode, p.stderr))
                results[p.returncode] += 1
            if results[0] == 0:
                raise RuntimeError(f"no decodes for {ext}")
            print(f"{ext} {args.count} cases, {results[0]} decoded, {results[1]} rejected", flush=True)


if __name__ == "__main__":
    main()
