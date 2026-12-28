#!/bin/sh
# Re-runs every check: unit tests, the comparisons with ImageMagick, and the timings.
#
#   ./verify.sh [REFERENCE_DIR]     default: build/reference, built if missing
set -eu
cd "$(dirname "$0")"
ref=${1:-build/reference}
mkdir -p build evidence
[ -x "$ref/plain/bin/magick" ] && [ -x "$ref/full/bin/magick" ] || reference/build.sh "$ref"
our=build/bloodmagick
full=$ref/full/bin/magick
blood check
blood test
blood build bloodmagick.main -o $our
# -resize, sample by sample
python3 compat/compare.py --reference "$ref/plain/bin/magick" --bloodmagick $our --json evidence/compare.json
python3 compat/compare.py --reference "$ref/plain/bin/magick" --bloodmagick $our --plain
# Everything else
python3 compat/suite.py --reference "$full" --bloodmagick $our --json evidence/suite.json
python3 compat/files.py --reference "$full" --bloodmagick $our --fuzz 2000
python3 compat/cli.py --reference "$full" --bloodmagick $our
python3 compat/speed.py --reference "$full" --bloodmagick $our --json evidence/speed.json
