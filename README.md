# bloodmagick

A fast stand-in for everyday ImageMagick, written in [Blood](https://github.com/anomalyco/blood).
Same commands, same pictures, one 3 MB program.

> **Young project.** Try your own commands before you rely on it. Most things it can't do stop with an
> error; the [few options it ignores](docs/compatibility.md#not-supported) are listed.

## Get started

You need Blood 0.0.25.

```sh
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
blood build bloodmagick --emit cdylib -o build/libbloodmagick.so
```

See [docs/c-ffi.md](docs/c-ffi.md) for the API overview, ownership rules, and examples.

## What it does

- **Files:** PNG, JPEG, WebP, GIF, TIFF, BMP, ICO, QOI and PNM. It also reads SVG and writes PDF.
- **Editing:** resize, crop, rotate, distort, colour, blur, sharpen, text, drawing, layers and animation.
- **Not included:** HEIC, AVIF, PSD, camera raw, reading PDF, CMYK, colour profile conversion, and
  rarer effects.

[docs/compatibility.md](docs/compatibility.md) has the full lists and the known differences.

## How close it is

Compared with ImageMagick 7.1.2-40 on x86-64:

| Check | Result |
|---|---|
| `-resize` | 2,966 of 2,966 cases agree to the last bit, or are refused by both |
| 349 other commands | 308 exact, 27 nearly the same, 11 drawn or dithered differently, 3 different on purpose |
| 145 shell commands | 140 alike in output, files and exit codes; 5 known differences |
| Files | 32 read exactly alike, 30 written and read back correctly |

## How fast it is

A 12-megapixel photo-like picture on an eight-core Intel Xeon virtual machine (vs ImageMagick 6.9.11-60 Q16, 5-run medians):

| Task | ImageMagick | bloodmagick | Eight cores | One core |
|---|---|---|---|---|
| JPEG to half size | 257 ms | 117 ms | 2.2x | 1.8x |
| Web photo: orient, strip, resize, sharpen | 248 ms | 107 ms | 2.3x | 2.1x |
| JPEG to 1600-pixel WebP | 377 ms | 142 ms | 2.7x | 1.7x |
| JPEG to PNG | 7080 ms | 1635 ms | 4.3x | 4.3x |
| Blur | 1288 ms | 156 ms | 8.3x | 4.8x |
| JPEG saved again at quality 85 | 443 ms | 209 ms | 2.1x | 0.8x |
| JPEG to 200-pixel thumbnail | 159 ms | 107 ms | 1.5x | 0.8x |

Over all 26 timed commands the median is **2.1x** on eight cores (every command faster, from 1.2x to 8.3x, including `-rotate 10` at 1.7x) and **1.8x** on one core (0.6x to 4.8x). All timings are in [evidence/speed.json](evidence/speed.json).

## Check it yourself

```sh
./verify.sh
```

This builds ImageMagick from a pinned commit if needed, then runs the tests, comparisons and timings.
[reference/build.sh](reference/build.sh) lists what it needs.

## Licence

[Apache 2.0](LICENSE). Parts come from ImageMagick, libjpeg, libwebp and Blood; see [NOTICE](NOTICE)
and [LICENSES](LICENSES). Not affiliated with ImageMagick Studio LLC.
