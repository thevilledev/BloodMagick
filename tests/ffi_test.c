#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "bloodmagick.h"

static void test_version_and_null_safety(void) {
    assert(bm_abi_version() == BM_ABI_VERSION);
    const char *ver = bm_version();
    assert(ver != NULL && strlen(ver) > 0);

    /* Safe no-ops on NULL / 0 / bogus handles. */
    bm_bytes_free(NULL);
    bm_string_free(NULL);
    bm_free(0);
    bm_free(0x12345678ULL);
    assert(bm_clone(0) == 0);
    assert(bm_clear(0) == BM_ERR_INVALID_ARG);
    assert(bm_image_count(0) == 0);
    assert(bm_width(0) == 0);
    assert(bm_height(0) == 0);
    assert(bm_channels(0) == 0);
    assert(bm_depth(0) == 0);
    assert(bm_has_alpha(0) == -1);
    assert(bm_last_error_dup(0) == NULL);
    assert(bm_format_dup(0) == NULL);

    bm_wand_t w = bm_new();
    assert(w != 0);

    /* Null pointer checks never trap. */
    assert(bm_load_bytes(w, NULL, 32, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_load_file(w, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_save_file(w, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_encode_bytes(w, "png", NULL, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_export_rgba8(w, NULL, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_import_rgba8(w, NULL, 16, 2, 2) == BM_ERR_INVALID_ARG);
    assert(bm_resize_geometry(w, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_crop_geometry(w, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_set_background(w, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_set_define(w, NULL, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_set_option(w, NULL, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_colorspace(w, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_apply_operator(w, NULL, NULL, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_wand_exec(w, -1, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_wand_exec(w, 2, NULL) == BM_ERR_INVALID_ARG);
    assert(bm_blur(w, NAN, 1.0) == BM_ERR_INVALID_ARG);
    assert(bm_rotate(w, INFINITY) == BM_ERR_INVALID_ARG);

    /* Untrusted / corrupt image bytes fail cleanly with BM_ERR_DECODE. */
    const uint8_t garbage[] = { 0x00, 0x01, 0x02, 0x03, 0xff, 0xfe, 0x42 };
    assert(bm_load_bytes(w, garbage, sizeof(garbage), NULL) == BM_ERR_DECODE);

    /* Error reporting: too-small buffer reports needed length, then full buffer succeeds. */
    char tiny[4] = {0};
    uint64_t needed = 0;
    assert(bm_last_error(w, tiny, sizeof(tiny), &needed) == BM_ERR_BUFFER_TOO_SMALL);
    assert(needed > sizeof(tiny));
    assert(tiny[3] == '\0');

    char full[256] = {0};
    uint64_t needed2 = 0;
    assert(bm_last_error(w, full, sizeof(full), &needed2) == BM_OK);
    assert(needed2 == needed);
    assert(strlen(full) == needed);

    char *dup = bm_last_error_dup(w);
    assert(dup != NULL);
    assert(strcmp(dup, full) == 0);
    bm_string_free(dup);

    bm_clear_error(w);
    assert(bm_last_error_dup(w) == NULL);

    /* Double free and stale handle are safe. */
    bm_free(w);
    bm_free(w);
    assert(bm_resize(w, 4, 4) == BM_ERR_INVALID_ARG);
}

static void test_rgba_encode_decode_and_transforms(void) {
    bm_wand_t w = bm_new();
    assert(w != 0);

    /* Build a 16x8 RGBA8 test pattern. */
    const uint64_t width = 16;
    const uint64_t height = 8;
    uint8_t rgba[16 * 8 * 4];
    for (uint64_t y = 0; y < height; y++) {
        for (uint64_t x = 0; x < width; x++) {
            uint64_t o = (y * width + x) * 4;
            rgba[o + 0] = (uint8_t)(x * 16);
            rgba[o + 1] = (uint8_t)(y * 32);
            rgba[o + 2] = 128;
            rgba[o + 3] = 255;
        }
    }

    assert(bm_import_rgba8(w, rgba, sizeof(rgba), width, height) == BM_OK);
    assert(bm_image_count(w) == 1);
    assert(bm_width(w) == width);
    assert(bm_height(w) == height);
    assert(bm_channels(w) == 4);
    assert(bm_depth(w) == 8);
    assert(bm_has_alpha(w) == 1);

    /* Export RGBA8 and verify exact round-trip. */
    uint8_t *exported = NULL;
    uint64_t exported_len = 0;
    assert(bm_export_rgba8(w, &exported, &exported_len) == BM_OK);
    assert(exported != NULL);
    assert(exported_len == sizeof(rgba));
    assert(memcmp(exported, rgba, sizeof(rgba)) == 0);
    bm_bytes_free(exported);

    /* Encode to PNG, JPEG, WebP, QOI, BMP and verify decode round-trip. */
    const char *formats[] = { "png", "jpeg", "webp", "qoi", "bmp" };
    for (size_t i = 0; i < sizeof(formats) / sizeof(formats[0]); i++) {
        assert(bm_set_quality(w, 85) == BM_OK);
        uint8_t *enc = NULL;
        uint64_t enc_len = 0;
        assert(bm_encode_bytes(w, formats[i], &enc, &enc_len) == BM_OK);
        assert(enc != NULL && enc_len > 16);

        bm_wand_t decoded = bm_new();
        assert(decoded != 0);
        assert(bm_load_bytes(decoded, enc, enc_len, NULL) == BM_OK);
        assert(bm_width(decoded) == width);
        assert(bm_height(decoded) == height);

        char *fmt = bm_format_dup(decoded);
        assert(fmt != NULL && strlen(fmt) > 0);
        bm_string_free(fmt);

        bm_free(decoded);
        bm_bytes_free(enc);
    }

    /* Clone and test core transforms. */
    bm_wand_t w2 = bm_clone(w);
    assert(w2 != 0);

    assert(bm_set_filter(w, "Lanczos") == BM_OK);
    assert(bm_resize(w, 8, 4) == BM_OK);
    assert(bm_width(w) == 8 && bm_height(w) == 4);
    assert(bm_width(w2) == 16 && bm_height(w2) == 8);

    assert(bm_resize_geometry(w2, "50%") == BM_OK);
    assert(bm_width(w2) == 8 && bm_height(w2) == 4);

    assert(bm_crop(w, 4, 2, 1, 1) == BM_OK);
    assert(bm_width(w) == 4 && bm_height(w) == 2);

    assert(bm_rotate(w, 90.0) == BM_OK);
    assert(bm_width(w) == 2 && bm_height(w) == 4);

    assert(bm_flip(w) == BM_OK);
    assert(bm_flop(w) == BM_OK);
    assert(bm_auto_orient(w) == BM_OK);
    assert(bm_blur(w, 0.0, 1.0) == BM_OK);
    assert(bm_unsharp(w, 0.0, 1.0, 1.0, 0.05) == BM_OK);
    assert(bm_strip(w) == BM_OK);
    assert(bm_grayscale(w) == BM_OK);
    assert(bm_channels(w) == 2); /* gray + alpha */

    /* bm_wand_exec pipeline on in-memory wand. */
    const char *ops[] = { "-colorspace", "sRGB", "-negate", "-resize", "6x6!" };
    assert(bm_wand_exec(w, 5, ops) == BM_OK);
    assert(bm_width(w) == 6 && bm_height(w) == 6);
    assert(bm_channels(w) == 4);

    bm_free(w2);
    bm_free(w);
}

static void test_file_io_and_bm_run(void) {
    const char *out_png = "/tmp/bloodmagick_ffi_test_out.png";
    const char *out_webp = "/tmp/bloodmagick_ffi_test_out.webp";

    bm_wand_t w = bm_new();
    assert(w != 0);
    assert(bm_set_option(w, "-size", "32x24") == BM_OK);
    assert(bm_load_file(w, "gradient:red-blue") == BM_OK);
    assert(bm_width(w) == 32 && bm_height(w) == 24);
    assert(bm_save_file(w, out_png) == BM_OK);

    /* Reload from disk. */
    bm_wand_t w2 = bm_new();
    assert(w2 != 0);
    assert(bm_load_file(w2, out_png) == BM_OK);
    assert(bm_width(w2) == 32 && bm_height(w2) == 24);

    /* Execute full CLI pipeline in-process via bm_run. */
    const char *cli_args[] = { out_png, "-strip", "-resize", "16x12!", "-quality", "80", out_webp };
    char err[256] = {0};
    uint64_t err_needed = 0;
    assert(bm_run(7, cli_args, err, sizeof(err), &err_needed) == BM_OK);
    assert(err_needed == 0);

    /* Verify bm_run output file. */
    assert(bm_load_file(w2, out_webp) == BM_OK);
    assert(bm_width(w2) == 16 && bm_height(w2) == 12);

    /* Verify bm_run reports errors cleanly without trapping. */
    const char *bad_args[] = { "/tmp/does_not_exist_bloodmagick.png", out_webp };
    int32_t rc = bm_run(2, bad_args, err, sizeof(err), &err_needed);
    assert(rc == BM_ERR_OP);
    assert(err_needed > 0 && strlen(err) > 0);

    remove(out_png);
    remove(out_webp);
    bm_free(w2);
    bm_free(w);
}

int main(void) {
    test_version_and_null_safety();
    test_rgba_encode_decode_and_transforms();
    test_file_io_and_bm_run();
    printf("bloodmagick C FFI tests passed\n");
    return 0;
}
