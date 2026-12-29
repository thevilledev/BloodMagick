/*
 * BloodMagick C API
 *
 * Thread-safe, memory-safe C FFI for embedding BloodMagick in-process from
 * C, C++, Python, Go, Rust, Node.js, and other languages.
 *
 * Ownership rules:
 *   - Wand handles (`bm_wand_t`) returned by `bm_new` / `bm_clone` must be
 *     released with `bm_free`. Passing 0 or an already-freed handle is a no-op.
 *   - Byte buffers returned by `bm_encode_bytes` / `bm_export_rgba8` must be
 *     released with `bm_bytes_free`.
 *   - Strings returned by `bm_last_error_dup` / `bm_format_dup` must be
 *     released with `bm_string_free`.
 *   - The string returned by `bm_version` is statically allocated; do not free.
 */

#ifndef BLOODMAGICK_H
#define BLOODMAGICK_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define BM_ABI_VERSION 1u

typedef enum bm_status {
    BM_OK = 0,
    BM_ERR_INVALID_ARG = -1,
    BM_ERR_DECODE = -2,
    BM_ERR_ENCODE = -3,
    BM_ERR_OP = -4,
    BM_ERR_NO_IMAGE = -5,
    BM_ERR_BUFFER_TOO_SMALL = -6,
    BM_ERR_ALLOC = -7,
    BM_ERR_IO = -8
} bm_status_t;

/** Opaque handle to a BloodMagick image list and settings (0 = invalid). */
typedef uint64_t bm_wand_t;

/* --- Version & memory --- */

uint32_t bm_abi_version(void);
const char *bm_version(void);

void bm_bytes_free(uint8_t *ptr);
void bm_string_free(char *ptr);

/* --- Wand lifecycle --- */

bm_wand_t bm_new(void);
void bm_free(bm_wand_t wand);
bm_wand_t bm_clone(bm_wand_t wand);
int32_t bm_clear(bm_wand_t wand);

/* --- Error reporting --- */

/**
 * Copies the wand's last error message (NUL-terminated UTF-8) into `out_buf`.
 * If `out_needed` is non-NULL, writes the full message byte length (excluding
 * the NUL terminator). Returns `BM_ERR_BUFFER_TOO_SMALL` if `out_buf` is NULL
 * or `out_len <= *out_needed` when an error message is present.
 */
int32_t bm_last_error(bm_wand_t wand, char *out_buf, uint64_t out_len, uint64_t *out_needed);

/**
 * Returns a newly allocated NUL-terminated copy of the wand's last error, or
 * NULL if there is no error (or the handle is invalid). Free with `bm_string_free`.
 */
char *bm_last_error_dup(bm_wand_t wand);

void bm_clear_error(bm_wand_t wand);

/* --- Loading, saving, encoding & raw pixels --- */

/**
 * Decodes image bytes from memory into `wand`. `format_hint` may be NULL or ""
 * for automatic format detection (PNG, JPEG, WebP, GIF, TIFF, BMP, ICO, QOI,
 * PNM, SVG), or a raw format such as "rgb" / "rgba" / "gray".
 */
int32_t bm_load_bytes(bm_wand_t wand, const uint8_t *data, uint64_t len, const char *format_hint);

/** Loads from a file path or ImageMagick image spec (e.g. "in.jpg", "xc:red", "in.gif[0]"). */
int32_t bm_load_file(bm_wand_t wand, const char *path);

/** Saves to a file path or ImageMagick output spec (e.g. "out.webp", "png:out.bin"). */
int32_t bm_save_file(bm_wand_t wand, const char *path);

/**
 * Encodes the wand's images into `format` (e.g. "png", "jpeg", "webp", "gif",
 * "bmp", "tiff", "qoi", "ppm", "pdf"; NULL or "" keeps the current format).
 * On success, `*out_data` must be freed with `bm_bytes_free`.
 */
int32_t bm_encode_bytes(bm_wand_t wand, const char *format, uint8_t **out_data, uint64_t *out_len);

/** Replaces the wand's image list with an 8-bit sRGB+alpha image from `width * height * 4` RGBA bytes. */
int32_t bm_import_rgba8(bm_wand_t wand, const uint8_t *rgba, uint64_t len, uint64_t width, uint64_t height);

/**
 * Exports the wand's first image as contiguous 8-bit RGBA (`width * height * 4` bytes).
 * On success, `*out_rgba` must be freed with `bm_bytes_free`.
 */
int32_t bm_export_rgba8(bm_wand_t wand, uint8_t **out_rgba, uint64_t *out_len);

/* --- Inspection --- */

uint64_t bm_image_count(bm_wand_t wand);
uint64_t bm_width(bm_wand_t wand);
uint64_t bm_height(bm_wand_t wand);
uint64_t bm_channels(bm_wand_t wand);
uint64_t bm_depth(bm_wand_t wand);
/** Returns 1 if the first image has an alpha channel, 0 if not, -1 if empty/invalid. */
int32_t bm_has_alpha(bm_wand_t wand);
/** Returns 1 if the first image was decoded via recovery from a cut-off/damaged file, 0 if complete, -1 if empty/invalid. */
int32_t bm_is_incomplete(bm_wand_t wand);
/** Returns a newly allocated format string (e.g. "PNG"), or NULL. Free with `bm_string_free`. */
char *bm_format_dup(bm_wand_t wand);

/* --- Settings --- */

int32_t bm_set_quality(bm_wand_t wand, uint64_t quality);
int32_t bm_set_depth(bm_wand_t wand, uint64_t depth);
int32_t bm_set_filter(bm_wand_t wand, const char *filter_name);
int32_t bm_set_background(bm_wand_t wand, const char *colour);
int32_t bm_set_define(bm_wand_t wand, const char *key, const char *value);
int32_t bm_set_option(bm_wand_t wand, const char *opt, const char *value);

/* --- Core operations --- */

int32_t bm_resize(bm_wand_t wand, uint64_t width, uint64_t height);
int32_t bm_resize_geometry(bm_wand_t wand, const char *geometry);
int32_t bm_crop(bm_wand_t wand, uint64_t width, uint64_t height, int64_t x, int64_t y);
int32_t bm_crop_geometry(bm_wand_t wand, const char *geometry);
int32_t bm_rotate(bm_wand_t wand, double degrees);
int32_t bm_flip(bm_wand_t wand);
int32_t bm_flop(bm_wand_t wand);
int32_t bm_auto_orient(bm_wand_t wand);
int32_t bm_blur(bm_wand_t wand, double radius, double sigma);
int32_t bm_unsharp(bm_wand_t wand, double radius, double sigma, double amount, double threshold_val);
int32_t bm_strip(bm_wand_t wand);
int32_t bm_grayscale(bm_wand_t wand);
int32_t bm_colorspace(bm_wand_t wand, const char *space);
int32_t bm_apply_operator(bm_wand_t wand, const char *opt, const char *arg1, const char *arg2);

/* --- Pipeline & CLI execution --- */

/**
 * Executes a sequence of ImageMagick settings, operators, and/or input specs
 * directly against `wand` (e.g. `{"-strip", "-resize", "50%", "-unsharp", "0x1"}`).
 */
int32_t bm_wand_exec(bm_wand_t wand, int32_t argc, const char *const *argv);

/**
 * Executes a full BloodMagick CLI command in-process (`argv[0]` is the first
 * argument, not the program name). On error, writes the error message into
 * `err_buf` (if non-NULL) and sets `*err_needed` (if non-NULL).
 */
int32_t bm_run(int32_t argc, const char *const *argv, char *err_buf, uint64_t err_len, uint64_t *err_needed);

#ifdef __cplusplus
}
#endif

#endif /* BLOODMAGICK_H */
