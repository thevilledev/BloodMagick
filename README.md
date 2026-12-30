# bloodmagick

[![BloodPkg](https://bloodpkg.org/badge/thevilledev/bloodmagick.svg)](https://bloodpkg.org/pkg/thevilledev/bloodmagick/)

A fast stand-in for everyday ImageMagick, written in [Blood](https://github.com/anomalyco/blood).
Use familiar commands from the CLI or embed the C library.

> **Young project.** Try your own commands before you rely on it. Most things it can't do stop with an
> error; the [few options it ignores](docs/compatibility.md#not-supported) are listed.

## Get started

You need Blood 0.0.25.

```sh
blood pkg fetch
blood build bloodmagick.main -o build/bloodmagick
build/bloodmagick photo.jpg -resize 50% small.webp
```

To use it in place of ImageMagick, link the names your scripts call:

```sh
for name in magick convert identify mogrify composite montage compare; do
    ln -s "$PWD/build/bloodmagick" ~/bin/$name
done
```

### C library

BloodMagick also builds as a C shared or static library (`libbloodmagick`) with a C11 header at
[include/bloodmagick.h](include/bloodmagick.h):

```sh
./scripts/build-shared.sh build
```

See [docs/c-ffi.md](docs/c-ffi.md) for the API overview, ownership rules, and examples.

## What it does

- Read and write PNG, JPEG (including CMYK), WebP, GIF, TIFF, BMP, ICO, QOI, MIFF and PNM.
- Read [SVG paths, text, gradients, patterns, clips and masks](docs/compatibility.md#svg-input),
  read flattened PSD images, and write PDF. SVG supports embedded raster
  images and a subset of filters. Text includes implicit bidirectional ordering,
  Arabic joining, basic Devanagari, vertical runs and PNG colour emoji.
  External images, explicit bidi controls and other Indic scripts are refused.
  See the compatibility list for other restrictions.
- Resize, crop, rotate, change colours, convert ICC profiles, draw, add text and edit animations.

See [compatibility](docs/compatibility.md) for supported commands, limits and known differences.

## Where to start

- [CLI](src/main.blood) and [C API](src/ffi.blood) share the [command engine](src/engine/).
- [Core](src/core/) holds images, colour and resource limits. [Formats](src/formats/) handles file I/O.
- Image processing lives in [ops](src/ops/), [resize](src/resize/) and [draw](src/draw/).
- Run `blood test` for the [Blood tests](tests/blood/). The [C tests](tests/c/) exercise the library.

[ImageMagick comparisons](tests/compat/) and [benchmarks](bench/) are optional.
See [verification](docs/verification.md) for individual commands, the full `./verify.sh` run
and historical results.

## Licence

[Apache 2.0](LICENSE). Parts come from ImageMagick, libjpeg, libwebp and Blood; see [NOTICE](NOTICE)
and [LICENSES](LICENSES). Not affiliated with ImageMagick Studio LLC.
