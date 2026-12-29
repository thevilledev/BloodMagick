# Compatibility

The reference is ImageMagick 7.1.2-40 (Q16 HDRI), built from a pinned commit by
[tests/compat/reference/build.sh](../tests/compat/reference/build.sh). Some of its behaviour differs from older releases, for
example in what `compare -metric AE` counts. Everything here ran on x86-64.

## Supported

| Part | What works |
|---|---|
| Read and write | PNG, JPEG, WebP (animated), GIF (animated), TIFF, BMP, ICO, QOI, PNM, raw `rgb:` and `gray:`, `txt:` |
| Read only | SVG, PSD |
| Write only | PDF (one image a page), `info:`, `json:`, `histogram:` |
| Made images | `xc:`, `gradient:`, `radial-gradient:`, `label:`, `caption:`, `pattern:checkerboard`, `hald:` |
| Image lists | Parentheses, `-clone`, `-delete`, `-swap`, `-insert`, `mpr:`, `-write`, `file[0-3]`, `file[200x200]`, wildcards, stdin and stdout |
| Size and shape | `-resize` with 14 filters, `-thumbnail`, `-crop`, `-extent`, `-trim`, `-rotate`, `-distort` (SRT, Affine, Perspective, Arc, Barrel, Polar), `-shear`, `-border`, `-frame`, `-splice`, `-append`, `-deskew` |
| Colour | `-colorspace`, `-level`, `-gamma`, `-modulate`, `-normalize`, `-threshold`, `-colors`, `-remap`, `-clut`, `-hald-clut`, `-fx`, `-evaluate`, `-channel`, `-alpha` and more |
| Filters | `-blur`, `-sharpen`, `-unsharp`, `-edge`, `-emboss`, `-morphology`, `-convolve`, `-statistic`, `-shadow`, `-vignette` |
| Drawing | `-draw`, `-annotate`, `-font`, `-stroke`, `-gravity`, and 54 `-compose` modes |
| Animation | `-coalesce`, `-layers` (merge, flatten, optimize, compare-any and more), `-delay`, `-loop`, `-dispose` |
| Metadata | EXIF, XMP and ICC are kept; `-strip`, `-set`, `-profile`, `%[...]` escapes |

## Not supported

These stop with an error:

- **Formats:** reading PDF, PostScript, HEIC, AVIF, JPEG XL, and camera raw.
- **Rarer operators:** `-liquid-rescale`, `-fft`, `-kuwahara`, `-paint`, `-polaroid`, `-shade`, `-sketch`, and `-spread`.
- **Built-in pictures:** `wizard:`, `granite:`, and `netscape:`.

These are accepted but do nothing: options about displays and logging, and
`-quantize`, `-endian`, `-attenuate`, `-style`, `-weight` and `-stretch`. For a bold font,
name it with `-font`.

## Resource limits and `policy.xml`

`-limit`, `MAGICK_*_LIMIT` environment variables, `policy.xml` (`MAGICK_CONFIGURE_PATH`,
`$XDG_CONFIG_HOME/ImageMagick`, and standard ImageMagick 7 directories; `resource`, `coder`,
and `path` domains), `-list resource`, and `-list policy` are supported. Policy ceilings
cannot be raised by environment variables or `-limit`, and unreadable or malformed policy
files fail with an error.

- **No disk pixel cache:** `area` and `disk` do not spill to disk; `memory + map` is the
  hard RAM ceiling across all live images (including clones and animation frames), and
  operations exceeding it fail.
- **`thread`:** `-limit thread` is reported as unsupported at runtime (set `BLOOD_THREADS`
  before startup).

## Known differences

- **Edges of shapes and text** are smoothed a little differently. ImageMagick draws them slightly fatter.
- **Reduced palettes** (`-colors`, `-posterize`, GIF from photos) pick other colours and dither
  patterns. Blurred, they are no further from the original than ImageMagick's.
- **Lossy WebP** comes from an encoder written for this project. In our samples it was about as good
  as libwebp for its size, and up to 34% larger for pictures with transparency.
- **Text widths** can differ by a pixel or two, and the default font may be another one.
- **Noise** from `+noise` uses other random numbers.
- **Error messages** are worded differently, and `-list` is short.
- Differences on purpose, with reasons, are listed as `KNOWN` in
  [tests/compat/suite.py](../tests/compat/suite.py) and [tests/compat/cli.py](../tests/compat/cli.py).

## The checks

| Script | What it compares |
|---|---|
| [tests/compat/compare.py](../tests/compat/compare.py) | `-resize` in 2,966 cases, by raw 32-bit samples and written files |
| [tests/compat/suite.py](../tests/compat/suite.py) | 349 commands, graded by how far the pictures are apart |
| [tests/compat/cli.py](../tests/compat/cli.py) | 145 shell commands: output, exit codes and files made |
| [tests/compat/files.py](../tests/compat/files.py) | Files read and written by both programs, and damaged files |
| [bench/speed.py](../bench/speed.py) | 26 commands, timed on one core and on all |
