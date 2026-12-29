#!/usr/bin/env bash
# Run the native tests, ImageMagick comparisons and timings.
# Usage: ./verify.sh [REFERENCE_DIR]     default: .blood/reference, built if missing
set -euo pipefail
cd "$(dirname "$0")"
# Blood skips .blood/ when scanning the package for symlinks created by ImageMagick.
ref=${1:-.blood/reference}
reports=build/reports
mkdir -p "$reports"
plain="$ref/plain/bin/magick"
full="$ref/full/bin/magick"
if [[ ! -x "$plain" || ! -x "$full" ]]; then
    tests/compat/reference/build.sh "$ref"
fi

our=build/bloodmagick
blood check
blood test
blood build bloodmagick.main -o "$our"

# Compare both resize implementations against the same reference.
python3 tests/compat/compare.py --reference "$plain" --bloodmagick "$our" --json "$reports/compare.json"
python3 tests/compat/compare.py --reference "$plain" --bloodmagick "$our" --plain --json "$reports/compare-plain.json"

python3 tests/compat/suite.py --reference "$full" --bloodmagick "$our" --json "$reports/suite.json"
python3 tests/compat/files.py --reference "$full" --bloodmagick "$our" --fuzz 2000 | tee "$reports/files.log"
python3 tests/compat/cli.py --reference "$full" --bloodmagick "$our" | tee "$reports/cli.log"
python3 bench/speed.py --reference "$full" --bloodmagick "$our" --json "$reports/speed.json"
