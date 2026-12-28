# Compatibility

The reference is ImageMagick 7.1.2-40 (Q16 HDRI), built from a pinned commit by
[reference/build.sh](../reference/build.sh). Some of its behaviour differs from older releases, for
example in what `compare -metric AE` counts. Everything here ran on x86-64.

## Supported

| Part | What works |
|---|---|
| Read and write | PNG, JPEG, WebP, GIF (animated), TIFF, BMP, ICO, QOI, PNM, raw `rgb:` and `gray:`, `txt:` |
| Read only | SVG |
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

- **Formats:** reading PDF, PostScript, PSD, HEIC, AVIF, JPEG XL, camera raw and MIFF; animated WebP.
- **Colour management:** CMYK, and converting between two ICC profiles. Attaching or removing one works.
- **Rarer operators:** `-liquid-rescale`, `-canny`, `-clahe`, `-connected-components`, `-fft`,
  `-kuwahara`, `-local-contrast`, `-mask`, `-paint`, `-polaroid`, `-selective-blur`, `-shade`,
  `-sketch`, `-spread`, and `compare -subimage-search`.
- **Built-in pictures:** `rose:`, `logo:` and `plasma:`.

These are accepted but do nothing: options about displays, logging and limits, and `-interpolate`,
`-quantize`, `-endian`, `-intent`, `-attenuate`, `-style`, `-weight` and `-stretch`. For a bold font,
name it with `-font`.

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
  [compat/suite.py](../compat/suite.py) and [compat/cli.py](../compat/cli.py).

## The checks

| Script | What it compares |
|---|---|
| [compat/compare.py](../compat/compare.py) | `-resize` in 2,966 cases, by raw 32-bit samples and written files |
| [compat/suite.py](../compat/suite.py) | 349 commands, graded by how far the pictures are apart |
| [compat/cli.py](../compat/cli.py) | 145 shell commands: output, exit codes and files made |
| [compat/files.py](../compat/files.py) | Files read and written by both programs, and damaged files |
| [compat/speed.py](../compat/speed.py) | 26 commands, timed on one core and on all |
