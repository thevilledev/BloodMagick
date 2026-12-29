#!/bin/sh
# Builds the ImageMagick that bloodmagick is compared with, from one pinned commit.
#
#   tests/compat/reference/build.sh DIR
#
# leaves three programs:
#   DIR/plain/bin/magick   -O2, the usual baseline for x86-64
#   DIR/fast/bin/magick    -O3 for AVX2 machines, so that benchmarks are fair
#   DIR/full/bin/magick    as fast, with JPEG, WebP, TIFF and text, for everything but -resize
#
# -ffp-contract=off matters: with fused multiply-add, GCC would change the last bits.
# Needs git, make, GCC, and the development files for zlib, libpng, libjpeg-turbo, libwebp, libtiff,
# FreeType, Fontconfig and LittleCMS.
set -eu
[ $# -eq 1 ] || { echo "usage: $0 DIR" >&2; exit 2; }
commit=e68ac92fd24c70b467e36a4d931f808a120f1b72
mkdir -p "$1"
root=$(cd "$1" && pwd)
if [ ! -d "$root/src" ]; then
    git init -q "$root/src"
    git -C "$root/src" fetch -q --depth 1 https://github.com/ImageMagick/ImageMagick "$commit"
    git -C "$root/src" checkout -q FETCH_HEAD
fi
[ "$(git -C "$root/src" rev-parse HEAD)" = "$commit" ] || { echo "$root/src is at the wrong commit" >&2; exit 1; }
without_text="--without-fontconfig --without-freetype"
build() {
    mkdir -p "$root/obj-$1"
    (
        cd "$root/obj-$1"
        "$root/src/configure" --prefix="$root/$1" --disable-shared --enable-static --without-modules \
            --without-x --without-magick-plus-plus --without-perl --disable-docs \
            --with-quantum-depth=16 --enable-hdri $3 \
            --without-raqm --without-pango --without-gvc CC=gcc CFLAGS="$2" >configure.log 2>&1
        make -j"$(nproc)" >make.log 2>&1
        make install >install.log 2>&1
    )
    "$root/$1/bin/magick" -version | head -n 1
}
build plain "-O2 -ffp-contract=off" "$without_text"
fast="-O3 -ffp-contract=off"
[ "$(uname -m)" != x86_64 ] || fast="-O3 -march=x86-64-v3 -mtune=native -ffp-contract=off"
build fast "$fast" "$without_text"
build full "$fast" "--with-fontconfig --with-freetype"
