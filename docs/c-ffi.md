# C FFI (`libbloodmagick`)

BloodMagick exports a versioned, memory-safe C11 ABI in [include/bloodmagick.h](../include/bloodmagick.h)
for embedding image decoding, editing, and encoding in-process from C, C++, Python, Go, Rust, Node.js,
and other hosts.

## Building

Shared library (recommended — on Linux, builds Blood's direct `--emit cdylib`, sets the
`libbloodmagick.so.1` SONAME via `patchelf`, and sets `DF_1_NODELETE` in `DT_FLAGS_1` so Blood's
worker pool stays mapped after `dlclose()`). Requires `patchelf` and `python3` on Linux.
In addition to `bm_*`, Blood's cdylib exports five runtime symbols: `blood_cdylib_last_trap`,
`blood_last_trap_code`, `blood_last_trap_msg`, `blood_thread_enter`, and `blood_thread_leave`.

```sh
./scripts/build-shared.sh build
```

Static library only:

```sh
blood build bloodmagick --emit staticlib -o build/libbloodmagick.a
```

Compile and run the C tests (including the `dlclose()` stress test):

```sh
cc -std=c11 -Wall -Wextra -Werror -Iinclude tests/c/ffi_test.c \
   -Lbuild -Wl,-rpath,'$ORIGIN' -lbloodmagick -lm -o build/ffi_test
./build/ffi_test

cc -std=c11 -Wall -Wextra -Werror tests/c/ffi_dlclose_test.c -ldl -o build/ffi_dlclose_test
./build/ffi_dlclose_test build/libbloodmagick.so
```

## Ownership and safety

- **Opaque wand handles (`bm_wand_t`):** created with `bm_new()` or `bm_clone()`, released with
  `bm_free()`. Handles are type-checked; `0`, double-free, and stale handles never trap or crash.
- **Byte buffers (`uint8_t *`):** returned by `bm_encode_bytes()` and `bm_export_rgba8()`, released
  with `bm_bytes_free()`.
- **Heap strings (`char *`):** returned by `bm_last_error_dup()` and `bm_format_dup()`, released
  with `bm_string_free()`.
- **Static strings:** `bm_version()` returns a static string; do not free it.
- **Error reporting:** functions return `BM_OK` (`0`) on success or a negative `bm_status_t` code on
  failure. Read details with `bm_last_error()` (caller buffer) or `bm_last_error_dup()`.
- **State after failure:** if an operator fails in `bm_wand_exec()`, `bm_apply_operator()`, or any
  transform call, the wand retains its image list with the same count and any open `( ... )` groups
  are unwound to their prior depth so the wand remains usable. In multi-step `bm_wand_exec()`
  pipelines (such as `{"-resize", "50%", "-sketch", "0x1"}`), operators that finished before the
  failing step remain applied; clone the wand first with `bm_clone()` if you need full rollback.

## C example

```c
#include <stdio.h>
#include "bloodmagick.h"

int main(void) {
    bm_wand_t w = bm_new();
    if (bm_load_file(w, "photo.jpg") != BM_OK) {
        char *err = bm_last_error_dup(w);
        fprintf(stderr, "load failed: %s\n", err ? err : "unknown");
        bm_string_free(err);
        bm_free(w);
        return 1;
    }

    bm_auto_orient(w);
    bm_strip(w);
    bm_resize_geometry(w, "1200x1200>");
    bm_set_quality(w, 85);

    uint8_t *webp = NULL;
    uint64_t webp_len = 0;
    if (bm_encode_bytes(w, "webp", &webp, &webp_len) == BM_OK) {
        /* use webp[0..webp_len] */
        bm_bytes_free(webp);
    }

    bm_free(w);
    return 0;
}
```

## Full operator pipelines

To invoke any BloodMagick operator sequence without writing individual wrapper calls:

- `bm_wand_exec(wand, argc, argv)` runs ImageMagick settings/operators directly on the wand's
  in-memory image list (e.g. `{"-strip", "-resize", "50%", "-unsharp", "0x1"}`).
- `bm_run(argc, argv, err_buf, err_len, &err_needed)` runs a full CLI invocation in-process.

## Rust and Go examples

Self-contained examples demonstrating wand lifecycle, image generation/loading, transforms,
`bm_wand_exec` pipelines, quality/encoding, error reporting, and buffer/string cleanup live under
[examples/rust](../examples/rust) and [examples/go](../examples/go).

Build the shared library first:

```sh
./scripts/build-shared.sh build
```

### Rust

[examples/rust/src/main.rs](../examples/rust/src/main.rs) wraps `libbloodmagick` with RAII (`Drop`),
typed `Result` errors, and no external crate dependencies. [examples/rust/build.rs](../examples/rust/build.rs)
links against `../../build` by default (override with `BLOODMAGICK_LIB_DIR`) and embeds an `rpath`:

```sh
cargo run --manifest-path examples/rust/Cargo.toml
# Or pass an input image path:
cargo run --manifest-path examples/rust/Cargo.toml -- photo.jpg
```

### Go

[examples/go/main.go](../examples/go/main.go) uses `cgo` against `include/bloodmagick.h` and links
against `../../build` with an embedded `rpath` (override with `CGO_CFLAGS` / `CGO_LDFLAGS` if
`libbloodmagick` is installed elsewhere):

```sh
(cd examples/go && go run .)
# Or pass an input image path:
(cd examples/go && go run . ../../photo.jpg)
```
