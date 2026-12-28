#!/bin/sh
# Builds libbloodmagick as a shared library that is safe to dlclose and carries a SONAME.
#
#   scripts/build-shared.sh [OUT_DIR]     default: build
#
# Linking the static library with -Wl,-z,nodelete keeps Blood's thread-pool workers mapped
# after dlclose (required by hosts such as PHP that unload extensions at exit).
set -eu
out=${1:-build}
mkdir -p "$out"
static="$out/libbloodmagick.a"
blood build bloodmagick --emit staticlib -o "$static"
cc_bin=${CC:-cc}
case "$(uname -s)" in
    Linux)
        map="$out/ffi.map"
        printf '{ global: bm_*; local: *; };\n' > "$map"
        "$cc_bin" -shared -o "$out/libbloodmagick.so.1" \
            -Wl,--whole-archive "$static" -Wl,--no-whole-archive \
            -Wl,-z,nodelete -Wl,-soname,libbloodmagick.so.1 \
            -Wl,--version-script="$map" -lpthread -ldl -lm
        # Hard-link (not symlink) because `blood check` refuses symlinks inside the package tree.
        ln -f "$out/libbloodmagick.so.1" "$out/libbloodmagick.so" 2>/dev/null || cp -f "$out/libbloodmagick.so.1" "$out/libbloodmagick.so"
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
