# Compatibility

BloodMagick targets ImageMagick 7.1.2-40 (Q16 HDRI). Older releases differ, for example in
what `compare -metric AE` counts. See [verification](verification.md) for the pinned build,
comparison suites and results.

## Supported

| Part | What works |
|---|---|
| Read and write | PNG, JPEG (including CMYK), MIFF, WebP (animated), GIF (animated), TIFF, BMP, ICO, QOI, PNM, raw `rgb:` and `gray:`, `txt:` |
| Read only | SVG, PSD (merged image) |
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

## SVG input

The native renderer uses the incantation SVG parser and painter. It reads paths,
basic shapes, transforms, nested viewports, group opacity, inline styles,
solid fills, strokes, linear and radial gradients and local references. SVG content cannot
open files or fetch URLs. The font package reads TrueType and CFF outlines for
`-annotate`, `-draw`, `label:` and `caption:`. Font selection and policy checks
remain in BloodMagick.

Local `url(#id)` references support masks and clip paths on shapes and groups.
Masks use luminance times alpha by default. The renderer also supports
`mask-type="alpha"`, `maskUnits`, `maskContentUnits`, the mask region and nested
masks. Clip paths combine shapes and support `clip-rule`, `clipPathUnits`,
transforms and nested clipping. Missing references have no effect. Empty
masks and clip paths hide the target. Reference cycles produce an error.

CSS basic-shape clips, external references for masks and clips, and clipping
the root when both intrinsic dimensions are absent are refused. Clip geometry ignores paint, strokes, markers and filters.

The CLI can paint horizontal `<text>` and nested `<tspan>` outlines, including
inside masks and clips. It reads position and rotation lists, anchors,
spacing, baseline shifts, common baseline values, `textLength`, decoration
and `xml:space`. Text uses ordinary paint and stroke rules. A `<textPath>`
can follow a local path with a start offset. The renderer measures the
flattened curve at each glyph midpoint. Curved text, decorated spans and
mixed font sizes can differ from other renderers. Percentage positions in
nested SVGs use the outer viewport.

Set `-define svg:font-dir=/path/to/fonts` before the input to restrict the
catalogue to one directory tree. Otherwise the CLI searches installed fonts.
It matches family, width, weight and style by filename, trying regular faces
when variants are missing. Generic families use a fixed preference order
starting with Noto Sans, Noto Serif or Noto Mono for the corresponding
generic name. A missing glyph tries the next family in the list. If none
fits, decoding stops with the requested family in the error. SVG names are
never opened as paths. Font reads obey the application's path policy.

The font package supports Latin or default OpenType pair positioning,
mark-to-base attachment, ligatures and legacy kerning. Direction and
anchors apply to single-line chunks. The implicit Unicode bidi rules
keep numbers in order and mirror paired punctuation. Arabic uses joining
forms, lam-alef and individual mark attachments. Devanagari support
covers basic consonants, half forms, selected conjuncts and vowel signs
including pre-base i. Complex contextual substitutions and positioning
remain incomplete and may change letter forms or spacing.

Vertical text uses sideways Latin, upright CJK, vertical variants and
available vertical metrics. Single-strike CBDT/CBLC colour fonts with
PNG format 17 can supply emoji, including complete GSUB composition
ligatures. The PNG coder must be permitted. Each document is limited to
128 bitmap glyphs and 32 MiB for their encoded and decoded data.

The CLI refuses explicit bidi controls, cross-span shaping, complex
vertical text, stacked Arabic marks, Devanagari reph, other Indic
scripts, unsupported joiner sequences, `tref`, nested text paths,
stretching or reversing text on a path, and font shorthand. COLR layers
and SVG-in-OpenType colour glyphs are outside the bitmap subset.
The byte-only decoder has no font catalogue and refuses visible text.

### Painting and styling

Local paint servers support linear and radial gradients, focal circles,
pattern tiles, linked stops and local pattern templates. Gradients sample
a 256-entry colour table. Patterns use a clipped tile with nearest sampling.
The painter supports HSL and HSLA, fallback colours, percentage opacity,
dashed strokes, non-scaling strokes, paint order, marker orientation and
basic transform origins. Shape lengths support em, ex (half an em), rem
and viewport units. Markers use path tangents and an axis-aligned viewport
clip. Context paints and ICC colour syntax are refused.

Embedded stylesheets support element, class, ID, universal, compound, child
and descendant selectors, with specificity, source order and `!important`.
Imports, attribute selectors, pseudo-classes, CSS escapes and media queries
are unsupported. The first eligible graphical child of `switch` is selected
using English as the language preference and a limited set of SVG features.

Only base64 data images are decoded. The CLI accepts PNG, JPEG, single-frame
GIF and an embedded SVG without further images or text. Raster sampling is
bilinear. Embedded SVGs are rasterized at their natural size, which can
soften enlarged images. External files, web references, scripts, XML entity
declarations, SVGZ and `foreignObject` are unsupported.

### Layers and filters

The painter supports the 16 standard blend modes and isolated groups. Local
filters may use `feGaussianBlur`, `feOffset`, `feMerge`, `feFlood` and
`feColorMatrix`, named results, SourceGraphic and SourceAlpha. Blur uses a
bounded separable kernel. Offset rounds to device pixels. Matrix filters
default to linear RGB. Other operations use premultiplied device pixels.
Unsupported primitives, primitive subregions, external inputs, backdrop
inputs and linked filters are refused. Filter regions and rotated clips
can differ from the reference. The decoder limits intermediate memory,
primitive count and blur work. See the [render comparison](svg-differences.md)
for measured differences under the 2% RMSE test.

Put `-define svg:unsupported=ignore` **before** the input to request best-effort rendering.
This skips the check and font preparation. Text and other objects or effects may be missing from the result.

## Colour profiles

`-profile` attaches an ICC profile to an untagged image. Applying a different ICC profile to
a tagged image converts its pixels. `-black-point-compensation` maps the source black
point to the destination black while preserving D50 white for perceptual, relative
and saturation intents. `+black-point-compensation` disables it (the default).
Absolute colorimetric intent remains unsupported for profile transforms.

## Resource limits and `policy.xml`

`-limit`, `MAGICK_*_LIMIT` environment variables, `policy.xml` (`MAGICK_CONFIGURE_PATH`,
`$XDG_CONFIG_HOME/ImageMagick`, and standard ImageMagick 7 directories; `resource`, `coder`,
and `path` domains), `-list resource`, and `-list policy` are supported. Policy ceilings
cannot be raised by environment variables or `-limit`, and unreadable or malformed policy
files fail with an error.

Path rules check the supplied name and the resolved target (or the resolved parent
for new files). `@file` image lists, `label:`, `caption:`, `-annotate` and `-draw`
also check the `@` argument. Explicit font, profile and drawing image paths are
checked; installed fonts selected by family name are not. `-set`, `-format`,
`-label` and `-comment` keep `@file` literal rather than reading it.

C wands load policy on creation and clear. `bm_new` returns zero if policy loading
fails. As in the CLI, path checks are not a filesystem sandbox: use OS isolation
if another process can swap links between checking and opening a file.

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
