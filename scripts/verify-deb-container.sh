#!/usr/bin/env bash
# Verifies built BloodMagick .deb packages inside clean Debian/Ubuntu Docker containers.
#
# Usage:
#   scripts/verify-deb-container.sh <deb-dir> [image ...]
#
# Default images: mirror.gcr.io/library/debian:bookworm-slim mirror.gcr.io/library/ubuntu:24.04

set -euo pipefail

if [ $# -lt 1 ]; then
    echo "usage: $0 <deb-dir> [image ...]" >&2
    exit 1
fi

DEB_DIR="$(cd "$1" && pwd)"
shift

if [ $# -gt 0 ]; then
    IMAGES=("$@")
else
    IMAGES=("mirror.gcr.io/library/debian:bookworm-slim" "mirror.gcr.io/library/ubuntu:24.04")
fi

if ! command -v docker >/dev/null 2>&1; then
    echo "error: docker is required to verify .deb packages in containers" >&2
    exit 1
fi

for image in "${IMAGES[@]}"; do
    echo "=== Verifying .deb packages in ${image} ==="
    docker run --rm -v "${DEB_DIR}:/debs:ro" "$image" sh -eu -c '
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends gcc libc6-dev pkg-config

cd /tmp
cp /debs/bloodmagick_*.deb /debs/libbloodmagick1_*.deb /debs/libbloodmagick-dev_*.deb .
apt-get install -y -qq ./bloodmagick_*.deb ./libbloodmagick1_*.deb ./libbloodmagick-dev_*.deb

echo "--- CLI check ---"
bloodmagick --version
bloodmagick -size 64x48 xc:#336699 -resize 32x24! out.png
bloodmagick out.png out.webp
test -s out.png
test -s out.webp
id_png="$(bloodmagick identify -format "%m %wx%h" out.png)"
id_webp="$(bloodmagick identify -format "%m %wx%h" out.webp)"
echo "PNG:  ${id_png}"
echo "WEBP: ${id_webp}"
case "$id_png" in "PNG 32x24"*) ;; *) echo "unexpected PNG identify: $id_png" >&2; exit 1 ;; esac
case "$id_webp" in "WEBP 32x24"*) ;; *) echo "unexpected WEBP identify: $id_webp" >&2; exit 1 ;; esac

echo "--- pkg-config & C FFI check (without LD_LIBRARY_PATH) ---"
unset LD_LIBRARY_PATH
pkg-config --modversion bloodmagick
pkg-config --cflags --libs bloodmagick

cat > test.c <<'"'"'EOF'"'"'
#include <stdio.h>
#include <string.h>
#include <bloodmagick.h>

int main(void) {
    if (bm_abi_version() != BM_ABI_VERSION) {
        fprintf(stderr, "ABI mismatch: %u != %u\n", bm_abi_version(), BM_ABI_VERSION);
        return 1;
    }
    const char *ver = bm_version();
    if (!ver || ver[0] == '\0') {
        fprintf(stderr, "empty bm_version()\n");
        return 1;
    }
    bm_wand_t w = bm_new();
    if (w == 0) {
        fprintf(stderr, "bm_new failed\n");
        return 1;
    }
    uint8_t rgba[64 * 48 * 4];
    for (int y = 0; y < 48; y++) {
        for (int x = 0; x < 64; x++) {
            size_t i = (size_t)(y * 64 + x) * 4;
            rgba[i + 0] = (uint8_t)(x * 4);
            rgba[i + 1] = (uint8_t)(y * 5);
            rgba[i + 2] = 160;
            rgba[i + 3] = 255;
        }
    }
    if (bm_import_rgba8(w, rgba, sizeof(rgba), 64, 48) != BM_OK) {
        char *err = bm_last_error_dup(w);
        fprintf(stderr, "bm_import_rgba8 failed: %s\n", err ? err : "unknown");
        bm_string_free(err);
        bm_free(w);
        return 1;
    }
    if (bm_resize(w, 32, 24) != BM_OK) {
        fprintf(stderr, "bm_resize failed\n");
        bm_free(w);
        return 1;
    }
    if (bm_width(w) != 32 || bm_height(w) != 24) {
        fprintf(stderr, "unexpected dims: %lux%lu\n", (unsigned long)bm_width(w), (unsigned long)bm_height(w));
        bm_free(w);
        return 1;
    }
    uint8_t *png = NULL;
    uint64_t png_len = 0;
    if (bm_encode_bytes(w, "png", &png, &png_len) != BM_OK || png_len < 8 ||
        png[0] != 0x89 || png[1] != 0x50 || png[2] != 0x4e || png[3] != 0x47) {
        fprintf(stderr, "PNG encode failed\n");
        bm_bytes_free(png);
        bm_free(w);
        return 1;
    }
    bm_bytes_free(png);

    uint8_t *webp = NULL;
    uint64_t webp_len = 0;
    if (bm_encode_bytes(w, "webp", &webp, &webp_len) != BM_OK || webp_len < 12 ||
        memcmp(webp, "RIFF", 4) != 0 || memcmp(webp + 8, "WEBP", 4) != 0) {
        fprintf(stderr, "WebP encode failed\n");
        bm_bytes_free(webp);
        bm_free(w);
        return 1;
    }
    bm_bytes_free(webp);

    bm_free(w);
    printf("FFI OK (bloodmagick %s)\n", ver);
    return 0;
}
EOF

cc -std=c11 -Wall -Wextra -Werror test.c $(pkg-config --cflags --libs bloodmagick) -o test_shared
ldd ./test_shared | grep -F "libbloodmagick.so.1"
./test_shared

cc -std=c11 -Wall -Wextra -Werror test.c $(pkg-config --cflags bloodmagick) /usr/lib/*/libbloodmagick.a -lpthread -ldl -lm -o test_static
./test_static
'
done
