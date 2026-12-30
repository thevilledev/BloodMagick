"""Integration checks with an isolated font catalogue from the pinned suite."""
from pathlib import Path
import subprocess
import sys
import os
import tempfile

exe, suite = sys.argv[1:]
fonts = Path(suite) / "fonts"


def render(text, family="Noto Sans", extra=()):
    doc = (f'<svg width="100" height="40" xmlns="http://www.w3.org/2000/svg">'
           f'<text font-family="{family}" font-size="24" y="30">{text}</text></svg>')
    return subprocess.run([exe, "-background", "none", "-define",
                           f"svg:font-dir={fonts}", *extra, "svg:-", "rgba:-"],
                          input=doc.encode(), capture_output=True, timeout=5)


normal = render("office")
assert normal.returncode == 0 and any(normal.stdout), normal.stderr
fallback = render("office", "Missing Family, Noto Sans")
assert fallback.returncode == 0 and normal.stdout == fallback.stdout, fallback.stderr
for family in ("Missing Family", "../fonts/NotoSans-Regular.ttf", "https://example.com/font"):
    missing = render("ABC", family)
    assert missing.returncode > 0 and family.encode() in missing.stderr, missing.stderr
for script, family in (("مرحبا", "Amiri"), ("سلام", "Amiri"), ("بَب", "Amiri"),
                       ("कि", "Noto Sans Devanagari"), ("नमस्ते", "Noto Sans Devanagari"),
                       ("🏳️‍🌈", "Noto Color Emoji"),
                       ("😀", "Noto Color Emoji")):
    result = render(script, family)
    assert result.returncode == 0 and any(result.stdout), result.stderr
    if script == "😀":
        assert any(r != g or r != b for r, g, b, a in zip(*[result.stdout[i::4] for i in range(4)]) if a)
for script in ("ក", "ก", "अ्‍"):
    result = render(script)
    assert result.returncode > 0 and b"isn't supported" in result.stderr, result.stderr

# The catalogue comes from the operator. File policy still applies to every match.
with tempfile.TemporaryDirectory() as temp:
    Path(temp, "policy.xml").write_text(
        '<policymap><policy domain="path" rights="none" pattern="*.ttf"/></policymap>')
    os.environ["MAGICK_CONFIGURE_PATH"] = temp
    denied = render("ABC")
    assert denied.returncode > 0 and b"not authorized" in denied.stderr, denied.stderr
    Path(temp, "policy.xml").write_text(
        '<policymap><policy domain="coder" rights="none" pattern="PNG"/></policymap>')
    denied = render("😀", "Noto Color Emoji")
    assert denied.returncode > 0 and b"not authorized" in denied.stderr, denied.stderr
