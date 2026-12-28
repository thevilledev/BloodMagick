#!/usr/bin/env bash
# Packages BloodMagick release artifacts into OUT_DIR (default: dist):
#   - bloodmagick-<version>-<target>.tar.gz
#   - libbloodmagick-<version>-<target>.tar.gz
#   - On Linux:
#       bloodmagick_<deb_ver>_<deb_arch>.deb
#       libbloodmagick1_<deb_ver>_<deb_arch>.deb
#       libbloodmagick-dev_<deb_ver>_<deb_arch>.deb
#
# All symlink staging happens in a temporary directory outside the repository
# tree so `blood check` never encounters symlinks inside the package root.
#
# Usage:
#   scripts/package-release.sh --version <ver> --target <target> \
#       --bin <path/to/bloodmagick> --lib-dir <path/to/lib-build-dir> \
#       [--out-dir dist]

set -euo pipefail

VERSION=""
TARGET=""
BIN_PATH=""
LIB_DIR=""
OUT_DIR="dist"

while [ $# -gt 0 ]; do
    case "$1" in
        --version) VERSION="$2"; shift 2 ;;
        --target)  TARGET="$2";  shift 2 ;;
        --bin)     BIN_PATH="$2"; shift 2 ;;
        --lib-dir) LIB_DIR="$2"; shift 2 ;;
        --out-dir) OUT_DIR="$2"; shift 2 ;;
        -h|--help)
            sed -n '2,17p' "$0"
            exit 0
            ;;
        *)
            echo "error: unknown argument: $1" >&2
            exit 1
            ;;
    esac
done

if [ -z "$VERSION" ] || [ -z "$TARGET" ] || [ -z "$BIN_PATH" ] || [ -z "$LIB_DIR" ]; then
    echo "error: --version, --target, --bin, and --lib-dir are required" >&2
    exit 1
fi

if [ ! -x "$BIN_PATH" ]; then
    echo "error: CLI binary not found or not executable: $BIN_PATH" >&2
    exit 1
fi

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$OUT_DIR"
OUT_DIR="$(cd "$OUT_DIR" && pwd)"

SAFE_VERSION="${VERSION//\//-}"

# Extract base semver from package.blood as fallback for non-numeric dev versions.
PKG_VERSION="$(sed -n 's/^[[:space:]]*version:[[:space:]]*"\([^"]*\)".*/\1/p' "$REPO_ROOT/package.blood" | head -n 1)"
PKG_VERSION="${PKG_VERSION:-0.0.0}"

# Derive clean pkg-config version (strip leading 'v'), Debian control version
# (must start with a digit; '~' reserved strictly for the SemVer prerelease
# delimiter so hyphenated prereleases like 0.2.0-rc -> 0.2.0-rc-hotfix upgrade
# monotonically), and a GitHub-Release-safe filename version (no '~' or '+'
# that GitHub rewrites to '.' on upload, keeping SHA256SUMS.txt accurate).
PC_VERSION="${SAFE_VERSION#v}"
if [[ "$PC_VERSION" =~ ^[0-9] ]]; then
    if [[ "$PC_VERSION" == *-* ]]; then
        base="${PC_VERSION%%-*}"
        pre="${PC_VERSION#*-}"
        pre_deb="$(printf '%s' "$pre" | tr -cs '0-9A-Za-z.+' '.' | sed 's/^\.//; s/\.$//')"
        DEB_VERSION="${base}~${pre_deb:-0}"
    else
        DEB_VERSION="$PC_VERSION"
    fi
else
    sanitized="$(printf '%s' "$PC_VERSION" | tr -cs '0-9A-Za-z.+' '.' | sed 's/^\.//; s/\.$//')"
    DEB_VERSION="${PKG_VERSION}~${sanitized:-dev}"
    PC_VERSION="${PKG_VERSION}-${sanitized:-dev}"
fi
DEB_VERSION="$(printf '%s' "$DEB_VERSION" | tr -cs '0-9A-Za-z.+:~' '.')"
DEB_FILE_VERSION="$(printf '%s' "$PC_VERSION" | tr -cs '0-9A-Za-z._-' '.' | sed 's/^\.//; s/\.$//')"

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

# ---------------------------------------------------------------------------
# 1. CLI tarball: bloodmagick-<version>-<target>.tar.gz
# ---------------------------------------------------------------------------
cli_name="bloodmagick-${SAFE_VERSION}-${TARGET}"
cli_stage="${STAGE}/${cli_name}"
mkdir -p "$cli_stage"
install -m 0755 "$BIN_PATH" "${cli_stage}/bloodmagick"
cp "$REPO_ROOT/README.md" "$REPO_ROOT/LICENSE" "$REPO_ROOT/NOTICE" "$cli_stage/"
cp -R "$REPO_ROOT/LICENSES" "$cli_stage/"
tar -C "$STAGE" -czf "${OUT_DIR}/${cli_name}.tar.gz" "$cli_name"

# ---------------------------------------------------------------------------
# 2. SDK tarball: libbloodmagick-<version>-<target>.tar.gz
# ---------------------------------------------------------------------------
sdk_name="libbloodmagick-${SAFE_VERSION}-${TARGET}"
sdk_stage="${STAGE}/${sdk_name}"
mkdir -p "${sdk_stage}/include" "${sdk_stage}/lib/pkgconfig" "${sdk_stage}/docs"

install -m 0644 "$REPO_ROOT/include/bloodmagick.h" "${sdk_stage}/include/bloodmagick.h"
install -m 0644 "${LIB_DIR}/libbloodmagick.a" "${sdk_stage}/lib/libbloodmagick.a"

case "$TARGET" in
    linux-*)
        install -m 0755 "${LIB_DIR}/libbloodmagick.so.1" "${sdk_stage}/lib/libbloodmagick.so.1"
        ln -s "libbloodmagick.so.1" "${sdk_stage}/lib/libbloodmagick.so"
        libs_private="-lpthread -ldl -lm"
        ;;
    macos-*)
        install -m 0755 "${LIB_DIR}/libbloodmagick.1.dylib" "${sdk_stage}/lib/libbloodmagick.1.dylib"
        ln -s "libbloodmagick.1.dylib" "${sdk_stage}/lib/libbloodmagick.dylib"
        libs_private="-lpthread -lm"
        ;;
    *)
        echo "error: unsupported target: $TARGET" >&2
        exit 1
        ;;
esac

cat > "${sdk_stage}/lib/pkgconfig/bloodmagick.pc" <<EOF
prefix=\${pcfiledir}/../..
exec_prefix=\${prefix}
libdir=\${exec_prefix}/lib
includedir=\${prefix}/include

Name: bloodmagick
Description: Fast ImageMagick-compatible image processing C library
Version: ${PC_VERSION}
URL: https://github.com/thevilledev/BloodMagick
Libs: -L\${libdir} -lbloodmagick
Libs.private: ${libs_private}
Cflags: -I\${includedir}
EOF

cp "$REPO_ROOT/README.md" "$REPO_ROOT/LICENSE" "$REPO_ROOT/NOTICE" "$sdk_stage/"
cp "$REPO_ROOT/docs/c-ffi.md" "${sdk_stage}/docs/c-ffi.md"
cp -R "$REPO_ROOT/LICENSES" "$sdk_stage/"
tar -C "$STAGE" -czf "${OUT_DIR}/${sdk_name}.tar.gz" "$sdk_name"

# ---------------------------------------------------------------------------
# 3. Debian/Ubuntu .deb packages (Linux targets only)
# ---------------------------------------------------------------------------
case "$TARGET" in
    linux-x86_64)
        DEB_ARCH="amd64"
        MULTIARCH="x86_64-linux-gnu"
        ;;
    linux-arm64)
        DEB_ARCH="arm64"
        MULTIARCH="aarch64-linux-gnu"
        ;;
    macos-*)
        exit 0
        ;;
esac

if ! command -v dpkg-deb >/dev/null 2>&1; then
    echo "error: dpkg-deb is required to build .deb packages on Linux" >&2
    exit 1
fi

write_copyright() {
    local dest="$1"
    cat > "$dest" <<'EOF'
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: bloodmagick
Source: https://github.com/thevilledev/BloodMagick

Files: *
Copyright: 2026 The bloodmagick authors
License: Apache-2.0
 Licensed under the Apache License, Version 2.0.
 See LICENSE, NOTICE, and LICENSES/ in this directory for full terms and
 third-party attributions (ImageMagick, libjpeg, libwebp, and Blood).
EOF
}

build_deb() {
    local root="$1"
    local out_deb="$2"
    chmod 0755 "${root}/DEBIAN"
    chmod 0644 "${root}/DEBIAN/"*
    dpkg-deb --root-owner-group --build "$root" "$out_deb" >/dev/null
}

# 3a. bloodmagick (CLI)
pkg_cli="${STAGE}/deb-bloodmagick"
mkdir -p "${pkg_cli}/usr/bin" "${pkg_cli}/usr/share/doc/bloodmagick" "${pkg_cli}/DEBIAN"
install -m 0755 "$BIN_PATH" "${pkg_cli}/usr/bin/bloodmagick"
write_copyright "${pkg_cli}/usr/share/doc/bloodmagick/copyright"
install -m 0644 "$REPO_ROOT/LICENSE" "$REPO_ROOT/NOTICE" "$REPO_ROOT/README.md" \
    "${pkg_cli}/usr/share/doc/bloodmagick/"
cp -R "$REPO_ROOT/LICENSES" "${pkg_cli}/usr/share/doc/bloodmagick/"
cli_kb="$(du -sk "${pkg_cli}/usr" | awk '{print $1}')"
cat > "${pkg_cli}/DEBIAN/control" <<EOF
Package: bloodmagick
Version: ${DEB_VERSION}
Architecture: ${DEB_ARCH}
Maintainer: Ville Vesilehto <ville@vesilehto.fi>
Section: graphics
Priority: optional
Homepage: https://github.com/thevilledev/BloodMagick
Depends: libc6 (>= 2.34)
Installed-Size: ${cli_kb}
Description: Fast ImageMagick-compatible command-line image processor
 BloodMagick is a fast stand-in for everyday ImageMagick commands supporting
 PNG, JPEG, WebP, GIF, TIFF, BMP, ICO, QOI, PNM, SVG (read), and PDF (write).
EOF
build_deb "$pkg_cli" "${OUT_DIR}/bloodmagick_${DEB_FILE_VERSION}_${DEB_ARCH}.deb"

# 3b. libbloodmagick1 (shared runtime library)
pkg_lib="${STAGE}/deb-libbloodmagick1"
mkdir -p "${pkg_lib}/usr/lib/${MULTIARCH}" "${pkg_lib}/usr/share/doc/libbloodmagick1" "${pkg_lib}/DEBIAN"
install -m 0644 "${LIB_DIR}/libbloodmagick.so.1" "${pkg_lib}/usr/lib/${MULTIARCH}/libbloodmagick.so.1"
write_copyright "${pkg_lib}/usr/share/doc/libbloodmagick1/copyright"
install -m 0644 "$REPO_ROOT/LICENSE" "$REPO_ROOT/NOTICE" "${pkg_lib}/usr/share/doc/libbloodmagick1/"
cp -R "$REPO_ROOT/LICENSES" "${pkg_lib}/usr/share/doc/libbloodmagick1/"
lib_kb="$(du -sk "${pkg_lib}/usr" | awk '{print $1}')"
cat > "${pkg_lib}/DEBIAN/triggers" <<'EOF'
activate-noawait ldconfig
EOF
cat > "${pkg_lib}/DEBIAN/shlibs" <<EOF
libbloodmagick 1 libbloodmagick1 (>= ${DEB_VERSION})
EOF
cat > "${pkg_lib}/DEBIAN/control" <<EOF
Package: libbloodmagick1
Version: ${DEB_VERSION}
Architecture: ${DEB_ARCH}
Multi-Arch: same
Maintainer: Ville Vesilehto <ville@vesilehto.fi>
Section: libs
Priority: optional
Homepage: https://github.com/thevilledev/BloodMagick
Depends: libc6 (>= 2.34)
Installed-Size: ${lib_kb}
Description: Fast ImageMagick-compatible image processing C library (runtime)
 Shared runtime library (SONAME libbloodmagick.so.1) for embedding
 BloodMagick in-process from C, C++, Python, Go, Rust, and other languages.
EOF
build_deb "$pkg_lib" "${OUT_DIR}/libbloodmagick1_${DEB_FILE_VERSION}_${DEB_ARCH}.deb"

# 3c. libbloodmagick-dev (headers, static library, linker symlink, pkg-config)
pkg_dev="${STAGE}/deb-libbloodmagick-dev"
mkdir -p \
    "${pkg_dev}/usr/include" \
    "${pkg_dev}/usr/lib/${MULTIARCH}/pkgconfig" \
    "${pkg_dev}/usr/share/doc/libbloodmagick-dev" \
    "${pkg_dev}/DEBIAN"
install -m 0644 "$REPO_ROOT/include/bloodmagick.h" "${pkg_dev}/usr/include/bloodmagick.h"
ln -s "libbloodmagick.so.1" "${pkg_dev}/usr/lib/${MULTIARCH}/libbloodmagick.so"
install -m 0644 "${LIB_DIR}/libbloodmagick.a" "${pkg_dev}/usr/lib/${MULTIARCH}/libbloodmagick.a"
cat > "${pkg_dev}/usr/lib/${MULTIARCH}/pkgconfig/bloodmagick.pc" <<EOF
prefix=/usr
exec_prefix=\${prefix}
libdir=\${prefix}/lib/${MULTIARCH}
includedir=\${prefix}/include

Name: bloodmagick
Description: Fast ImageMagick-compatible image processing C library
Version: ${PC_VERSION}
URL: https://github.com/thevilledev/BloodMagick
Libs: -L\${libdir} -lbloodmagick
Libs.private: -lpthread -ldl -lm
Cflags: -I\${includedir}
EOF
chmod 0644 "${pkg_dev}/usr/lib/${MULTIARCH}/pkgconfig/bloodmagick.pc"
write_copyright "${pkg_dev}/usr/share/doc/libbloodmagick-dev/copyright"
install -m 0644 "$REPO_ROOT/LICENSE" "$REPO_ROOT/NOTICE" "$REPO_ROOT/docs/c-ffi.md" \
    "${pkg_dev}/usr/share/doc/libbloodmagick-dev/"
cp -R "$REPO_ROOT/LICENSES" "${pkg_dev}/usr/share/doc/libbloodmagick-dev/"
dev_kb="$(du -sk "${pkg_dev}/usr" | awk '{print $1}')"
cat > "${pkg_dev}/DEBIAN/control" <<EOF
Package: libbloodmagick-dev
Version: ${DEB_VERSION}
Architecture: ${DEB_ARCH}
Multi-Arch: same
Maintainer: Ville Vesilehto <ville@vesilehto.fi>
Section: libdevel
Priority: optional
Homepage: https://github.com/thevilledev/BloodMagick
Depends: libbloodmagick1 (= ${DEB_VERSION})
Installed-Size: ${dev_kb}
Description: Fast ImageMagick-compatible image processing C library (development files)
 C11 header (bloodmagick.h), static library, pkg-config metadata, and
 linker symlink for developing against libbloodmagick.
EOF
build_deb "$pkg_dev" "${OUT_DIR}/libbloodmagick-dev_${DEB_FILE_VERSION}_${DEB_ARCH}.deb"

echo "Packaged release artifacts in ${OUT_DIR}:"
ls -lh "${OUT_DIR}"/*.tar.gz "${OUT_DIR}"/*.deb
