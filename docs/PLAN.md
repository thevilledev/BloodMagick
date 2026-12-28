# bloodmagick: project plan

A replacement for ImageMagick 7 written in Blood: same commands, same pixels, less time, with evidence anyone can re-run.

> **Update, 28 Dec 2026.** The order below was changed on purpose. Instead of proving one operation at
> a time, the project now covers everyday ImageMagick use first: see the [README](../README.md) and
> [compatibility notes](compatibility.md) for what works, how it
> was checked and what is left out. The rare parts of ImageMagick, and its mistakes, are no longer a
> goal, so "fully compatible" in the sense of section 1 isn't either. The rest is kept as background.

Facts about both codebases come from their source on 27 Dec 2026: ImageMagick 7.1.2-40 (`e68ac92`) and Blood (`e02b43d`). Counts are approximate, taken by script. Nothing here has been built or benchmarked yet.

## 1. What we promise

"Fully compatible", "faster" and "provable" each need a definition that can fail a test.

| Word | Meaning here | Not promised |
|---|---|---|
| **Compatible** | For every case in a public matrix, bloodmagick gives the same pixels, metadata, exit code and machine-readable output as one pinned ImageMagick build | Identical compressed bytes; identical results to every ImageMagick build ever shipped |
| **Faster** | For every cell in a public benchmark matrix, the 95% confidence bound on `our time / their time` is below 1.0 | Faster on every possible input or machine |
| **Provable** | Each claim is labelled Proved, Exhaustive, Tested or Measured, with a command that reproduces it | A formal proof of the whole program |

**Why not a formal proof of everything?** ImageMagick has no formal specification; its behaviour is its C code. Blood also can't do it today: its docs say `requires` and `ensures` are runtime checks, "not a general static proof system". And speed is always a measurement.

**The release rule:** the README may say "fully compatible" or "faster than ImageMagick" only when the matching matrix is 100% green. Until then it shows the percentage.

## 2. Size of the job

| Surface | Count |
|---|---|
| ImageMagick C source (core, coders, wand) | ~511,000 lines |
| Coder source files | 147 |
| Registered format names | ~284 |
| Distinct command-line option names | ~320 |
| Compose operators | ~79 |
| Resize filters | ~33 |
| Distortion methods | ~18 |
| Colorspaces | ~40 |

This is a multi-year job for a team. The phases below are ordered so each one is useful alone.

## 3. Findings that shape the design

1. **`pkg/image` can't be the pixel core.** It stores 8-bit RGBA. ImageMagick defaults to 16-bit quantum with HDRI, which means floating-point channels. Building on 8-bit would break compatibility from the first command. Use `pkg/image` only as a codec where 8-bit is lossless.
2. **Blood is pre-alpha** and promises no backward compatibility before 1.0. Pin one compiler version and upgrade on purpose.
3. **Blood has what the kernels need:** portable SIMD, a thread pool, C imports and exports, allocation budgets (`@budget`), and `pkg/verify` for property tests and finite model checking.
4. **ImageMagick is not slow everywhere.** Its JPEG path uses an optimized C library. Expect the wins in pixel operations, chained commands and startup, and expect codecs to be hard.

## 4. Compatibility

### 4.1 Pin the reference

Build one reference container per CPU architecture: ImageMagick 7.1.2-40, Q16 HDRI, with fixed compiler, flags, delegate libraries, fonts and `policy.xml`. Publish the image digest.

One per architecture matters because compilers may fuse multiply-add on ARM but not on baseline x86-64, which changes the last bits of a float.

### 4.2 Compatibility classes

Every operation gets one class, recorded in `compat/matrix.toml`.

| Class | Requirement | Typical members |
|---|---|---|
| **A: exact** | Every channel value is bit-identical | Crop, flip, compose, resize, colour matrix, lossless codecs |
| **B: bounded** | Maximum error within a published limit, with a written reason | Operations that depend on the system maths library |
| **C: external** | Same external program or library, called the same way | PostScript and PDF via Ghostscript, some camera RAW |
| **X: excluded** | Named, with a reason | Any gap; blocks the "fully compatible" claim |

Moving an operation from A to B needs a reviewed explanation. B must not become a place to hide bugs.

### 4.3 What is compared

- Pixels, channel layout, depth, colourspace, page geometry and frame timing
- Profiles, EXIF and properties
- Exit code, and stdout for `identify`, `-format`, `info:`, `json:` and `txt:`
- stderr category (warning, error, missing delegate), not exact wording
- Option order, parentheses, `-write`, `mpr:`, filename globs and `%d` patterns
- Limits and denials from `policy.xml`

For lossy formats, compare decoded pixels from **both** encoders using the **same** decoder. Random operations use a fixed `-seed` and a single-threaded reference.

### 4.4 Sources of test cases

1. ImageMagick's own `tests/`, Magick++ and PerlMagick suites, run against our binary.
2. A generator that reads the option tables and produces every option with valid, edge and invalid values.
3. Pairs of options, since order changes results.
4. Random pipelines, shrunk automatically to the smallest failing command.
5. Real commands from public scripts, with licences checked.
6. Malformed files from fuzzing.

If ImageMagick has a bug, we match it by default and record it. Memory-safety bugs and security holes are never matched.

## 5. Architecture

```text
magick / convert / mogrify / identify / composite / montage / compare ...
        |
   cli        parse options in ImageMagick's order
        |
   plan       build an operation graph; fuse and tile only where exact
        |
   ops        resize, compose, colour, blur, distort, morphology, draw, fx
        |
   core       float channels, colourspace, virtual pixels, limits
        |
   codecs     native Blood, or C library behind one interface
        |
   capi       MagickWand and MagickCore symbols (last phase)
```

Key decisions:

- **Core type:** 32-bit float channels with 64-bit accumulators, matching Q16 HDRI. Add 8-bit and 16-bit fast paths only where equality is shown.
- **Two implementations of each kernel:** a plain scalar version that mirrors ImageMagick's arithmetic, and a fast version tested against it.
- **Pure operations:** kernels take pixels and return pixels. File and network access live only in `cli` and `codecs`, where Blood's effect types make them visible.
- **C libraries first, native later:** link the reference's own codec libraries to reach compatibility, then replace them one at a time when the native one is both equal and faster.

## 6. Performance

### 6.1 Where the speed comes from

| Technique | Why it helps | Effect on exactness |
|---|---|---|
| SIMD **across pixels**, not within one pixel's sum | Uses wide registers | Keeps each pixel's order of additions, so results can stay bit-identical |
| Fusing chained point operations | One pass over memory, not several | Safe only if intermediate rounding and clamping are kept |
| Tiled, cache-sized processing | Less memory traffic | None |
| Decoding only what is needed | A thumbnail need not decode the full image | Changes pixels for JPEG scaling, so only when the user asks as in ImageMagick |
| Fast startup and lazy configuration | Dominates small-image scripts | None |
| Fewer allocations and copies | Lower time and peak memory | None |

Any faster method that changes pixels goes behind `-define bloodmagick:fast=true`. It is off by default and never counted in headline results.

### 6.2 Benchmark matrix

- **Operations:** the 40 most-used, plus 10 realistic pipelines
- **Sizes:** 64 px, 1 MP, 12 MP, 100 MP
- **Inputs:** 8-bit, 16-bit and float; with and without alpha
- **Threads:** 1 and all cores
- **Machines:** one x86-64 and one ARM64, both named, with frequency scaling controlled
- **Metrics:** wall time, CPU time, peak memory, output size at equal quality

### 6.3 Fairness rules

- Compare against an optimized ImageMagick build **and** the common distribution package.
- Give both programs the same thread count, limits, storage and input.
- A cell counts only if the output passes its compatibility test in the same run.
- Alternate the two programs in random order, at least 30 pairs per cell.
- Report the bootstrap confidence interval of the paired time ratio, corrected for the number of cells.
- Publish raw samples, including every cell we lose.

## 7. Evidence

| Claim | Method | Label |
|---|---|---|
| No out-of-bounds access in our Blood code | Blood's compiler checks, with runtime traps where it can't prove safety | Proved or trapped, trusting the compiler |
| One-input 8-bit, 16-bit and 32-bit float kernels equal the scalar version | Run all inputs: at most 2^32 | **Exhaustive** |
| Two-input 16-bit kernels equal the scalar version | Run all 2^32 pairs | **Exhaustive** |
| Tile scheduler covers each tile once and never deadlocks | `pkg/verify` model checking, accepted only on `.Proved` | Proved for the stated finite model |
| Tile and crop arithmetic never overflows within limits | External solver such as Z3, on a written model | Proved for the model |
| Fast resize, blur and distort equal the scalar version | Property tests across sizes, edges and special floats | Tested |
| bloodmagick equals ImageMagick | Differential matrix from section 4 | Tested |
| Hot loops don't allocate | `@budget(max_heap_allocs: 0)` in tests | Checked on tested paths |
| Faster than ImageMagick | Section 6 | Measured |

`pkg/verify` separates `.Proved` from `.Bounded` and `.Sampled`. Our reports keep that distinction, and CI fails if a claim's label is stronger than its evidence.

**Trusted without proof:** the Blood compiler, Clang/LLVM, linked C libraries, the operating system and the CPU.

**One command to check it all:** `./verify.sh` fetches the pinned reference, runs the matrices and writes `evidence/report.json` with hashes of the inputs, outputs, compilers and machine details.

## 8. Phases

Each phase ends at a gate, not a date.

### Phase 0: Prove the idea

- Reference containers, comparison tool and benchmark runner
- Float pixel core; read and write MIFF, PNM and PNG
- `-crop`, `-resize` (Lanczos) and `-composite` (Over)

**Status:** `-resize` is done for four filters and passes this gate; see the README. `-crop`, `-composite`, MIFF and PNG are still to do. Work so far reads and writes PNM only, because whole PNM files can be compared byte for byte.

**Gate:** all three operations are class A and at least 1.5x faster on one thread at 12 MP. **If resize can't be both exact and faster, stop and rethink the promise.**

### Phase 1: Useful daily tool

- `magick`, `convert`, `identify` and `mogrify`
- PNG, JPEG, WebP, GIF, TIFF and BMP
- The 60 most-used options, with full parsing of parentheses and settings
- `policy.xml` and resource limits

**Gate:** 100% of the Phase 1 matrix passes, and no benchmark cell is slower.

### Phase 2: All pixel operations

- Every compose operator, filter, colourspace, distortion, morphology method and statistic
- `-fx`, quantization, dithering, `compare`, `composite` and `montage`

**Gate:** every operation is class A or B, with no X.

### Phase 3: Text, drawing and formats

- Fonts, `-annotate`, `-draw`, `caption:` and SVG
- Remaining coders, ranked by real use; HEIC, JPEG XL, EXR, PSD and RAW through C libraries
- `stream`, `conjure`, `import`, `display`, `animate` and `magick-script`

**Gate:** every format in the reference build's `-list format` reads and writes as the reference does.

### Phase 4: Library replacement

- MagickWand, then MagickCore C symbols, then Magick++
- Run the PerlMagick, Imagick (PHP) and RMagick (Ruby) test suites

**Gate:** those suites match their results on the reference. Only now is "drop-in replacement" accurate.

MagickCore exposes internal structs, so matching its binary interface may prove impractical. Decide after MagickWand; source compatibility is the fallback.

## 9. Risks

| Risk | Response |
|---|---|
| Exact results limit speed | Phase 0 tests this first, before large investment |
| Blood changes break the code | Pin the version; upgrade in separate changes with the full matrix |
| Compiler bug gives wrong pixels | Differential tests on optimized builds; compare scalar and SIMD |
| ImageMagick keeps changing | Support one pinned version; move the pin on a schedule |
| The long tail of formats stalls the project | Rank by use; publish the percentage honestly |
| Hostile image files | Fuzz every decoder; strict default limits; isolate C codecs in a separate process |
| Font output differs by machine | Pin font files and FreeType in the reference |

## 10. Licence and name

- ImageMagick's licence permits derived code with attribution and a copy of the licence. Record every ported file in `NOTICE`.
- It forbids using ImageMagick Studio's marks to imply endorsement. Say "compatible with ImageMagick" and add a non-affiliation note.
- Install as `bloodmagick`. Make the `magick` and `convert` links opt-in, so they don't replace an existing install.
- `voidfab/bloodmagic`, a Blood UI library, is one letter away. Settle the name before the first release.

## 11. First ten tasks

1. Create the repo; pin Blood and ImageMagick versions.
2. Build the x86-64 reference container and record its digest.
3. Write `compat-diff`: run both programs, compare pixels and metadata.
4. Extract the option tables into `compat/matrix.toml`.
5. Write the paired benchmark runner and its statistics.
6. Implement the float image type and MIFF reading and writing.
7. Port `-crop` and pass its matrix.
8. Port scalar Lanczos `-resize`; reach bit-identical output.
9. Add the SIMD version; test it against the scalar one.
10. Publish the Phase 0 report, whichever way it goes.
