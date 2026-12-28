#!/bin/sh
# Builds libbloodmagick as a shared library that is safe to dlclose and carries a SONAME.
#
#   scripts/build-shared.sh [OUT_DIR]     default: build
#
# On Linux, Blood links the cdylib directly for full codegen performance, then patchelf
# sets the SONAME and DF_1_NODELETE is set in DT_FLAGS_1 so Blood's worker pool stays
# mapped after dlclose (required by hosts such as PHP that unload extensions at exit).
set -eu
out=${1:-build}
os=$(uname -s)
if [ "$os" = Linux ] && ! command -v patchelf >/dev/null 2>&1; then
    echo "error: patchelf is required on Linux to set SONAME on libbloodmagick.so.1" >&2
    echo "install patchelf (e.g. apt-get install patchelf or pip install patchelf) and retry" >&2
    exit 1
fi
mkdir -p "$out"
static="$out/libbloodmagick.a"
blood build bloodmagick --emit staticlib -o "$static"
cc_bin=${CC:-cc}
case "$os" in
    Linux)
        so="$out/libbloodmagick.so.1"
        blood build bloodmagick --emit cdylib -o "$so"
        patchelf --set-soname libbloodmagick.so.1 "$so"
        python3 - "$so" <<'PY'
import struct, sys
path = sys.argv[1]
b = bytearray(open(path, "rb").read())
assert b[:6] == b"\x7fELF\x02\x01", "expected a 64-bit little-endian ELF file"
phoff, = struct.unpack_from("<Q", b, 32)
phnum, = struct.unpack_from("<H", b, 56)
done = False
for i in range(phnum):
    kind, _, off, _, _, size = struct.unpack_from("<IIQQQQ", b, phoff + 56 * i)
    if kind != 2:  # PT_DYNAMIC
        continue
    for at in range(off, off + size, 16):
        tag, value = struct.unpack_from("<qQ", b, at)
        if tag == 0x6FFFFFFB:  # DT_FLAGS_1
            struct.pack_into("<Q", b, at + 8, value | 8)  # DF_1_NODELETE
            done = True
assert done, "no DT_FLAGS_1 entry to set NODELETE in"
open(path, "wb").write(b)
PY
        # Hard-link (not symlink) because `blood check` refuses symlinks inside the package tree.
        ln -f "$so" "$out/libbloodmagick.so" 2>/dev/null || cp -f "$so" "$out/libbloodmagick.so"
        ;;
    Darwin)
        "$cc_bin" -dynamiclib -o "$out/libbloodmagick.1.dylib" \
            -Wl,-force_load,"$static" \
            -Wl,-install_name,@rpath/libbloodmagick.1.dylib \
            -Wl,-exported_symbol,_bm_\* -lpthread -lm
        ln -f "$out/libbloodmagick.1.dylib" "$out/libbloodmagick.dylib" 2>/dev/null || cp -f "$out/libbloodmagick.1.dylib" "$out/libbloodmagick.dylib"
        ;;
    *)
        echo "unsupported platform: $(uname -s)" >&2
        exit 1
        ;;
esac
