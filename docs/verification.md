# Checking BloodMagick

For everyday changes, run the same Blood checks as [CI](../.github/workflows/ci.yml)
from the repository root with Blood 0.0.28.

```sh
blood pkg fetch
blood check
blood lint
blood test
blood build bloodmagick.main -o build/bloodmagick
```

See [C library tests](c-ffi.md#building) for the shared library and unload checks.
The [CI workflow](../.github/workflows/ci.yml) also links the C tests statically.

## Compare with ImageMagick

Run `./verify.sh` on Linux to build the pinned ImageMagick 7.1.2-40 Q16 HDRI reference,
run Blood checks and tests, build the CLI, compare both programs and time them.
You need Bash, Python 3, Git, Make, GCC, G++, pkg-config, taskset and the development
libraries listed in the [reference builder](../tests/compat/reference/build.sh).

The default cache is `.blood/reference/`. Use `./verify.sh /path/to/reference` to reuse a
build elsewhere. Keep the reference outside the package or under `.blood/` because
ImageMagick creates symlinks that Blood rejects during package discovery. If you have
an old `build/reference/` cache, move it out of the package and rebuild at the new path.

To run individual checks after building the CLI, build the reference once and select a suite.

```sh
tests/compat/reference/build.sh .blood/reference
plain=.blood/reference/plain/bin/magick
full=.blood/reference/full/bin/magick
ours=build/bloodmagick

# Compare 32-bit samples and output files for the fast and plain resize paths.
python3 tests/compat/compare.py --reference "$plain" --bloodmagick "$ours"
python3 tests/compat/compare.py --reference "$plain" --bloodmagick "$ours" --plain

# Grade image operations, check files and compare command-line behaviour.
python3 tests/compat/suite.py --reference "$full" --bloodmagick "$ours"
python3 tests/compat/files.py --reference "$full" --bloodmagick "$ours" --fuzz 2000
python3 tests/compat/cli.py --reference "$full" --bloodmagick "$ours"

# Time each program on one core and on all available cores.
python3 bench/speed.py --reference "$full" --bloodmagick "$ours" --runs 7
```

The full run writes to ignored `build/reports/`. Each suite replaces its own report.
Check the exit status before using the results. A failure stops the run, so later
reports may be from an earlier invocation.

| Report | What to look for |
|---|---|
| `compare.json`, `compare-plain.json` | Mismatches and how many inputs the reference refused |
| `suite.json` | Per-command grades and known differences |
| `files.log` | Decode, encode, recovery and damaged-file checks. Crashes and timeouts save inputs under `failures/` |
| `cli.log` | Output, files, exit codes and resource limits |
| `speed.json` | Median timings and ratios for each command |

Keep regression cases in the tests. Attach raw reports to the relevant CI run or release
with the BloodMagick commit, Blood version, ImageMagick commit and build variant, command,
CPU, thread count and repetitions.

## Historical results

The [resize report][resize] records 2,844 matching outputs and 122 matching refusals.
The [operator report][suite] records 308 exact matches out of 349 commands. Both used
ImageMagick 7.1.2-40 on x86-64. The [timing report][speed] used ImageMagick 6.9.11-60
Q16 on an eight-core Xeon with five measured runs. The [original project plan][plan]
describes the early design.

[resize]: https://github.com/thevilledev/BloodMagick/blob/1b389a344d5d0ffa3915d02f14825ab091614f6d/evidence/compare.json
[suite]: https://github.com/thevilledev/BloodMagick/blob/1b389a344d5d0ffa3915d02f14825ab091614f6d/evidence/suite.json
[speed]: https://github.com/thevilledev/BloodMagick/blob/1b389a344d5d0ffa3915d02f14825ab091614f6d/evidence/speed.json
[plan]: https://github.com/thevilledev/BloodMagick/blob/1b389a344d5d0ffa3915d02f14825ab091614f6d/docs/PLAN.md
