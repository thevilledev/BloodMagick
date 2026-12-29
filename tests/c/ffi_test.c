#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <unistd.h>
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
    assert(bm_is_incomplete(0) == -1);
    assert(bm_is_incomplete(w) == 0);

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

static void test_failed_operators_preserve_images(void) {
    /* 1. Unknown operator via bm_wand_exec and bm_apply_operator. */
    bm_wand_t w = bm_new();
    assert(w != 0);
    assert(bm_set_option(w, "-size", "20x16") == BM_OK);
    assert(bm_load_file(w, "gradient:red-blue") == BM_OK);
    assert(bm_image_count(w) == 1);

    const char *unk[] = { "-sketch", "0x1" };
    assert(bm_wand_exec(w, 2, unk) == BM_ERR_OP);
    assert(bm_image_count(w) == 1);
    assert(bm_width(w) == 20 && bm_height(w) == 16);
    assert(bm_apply_operator(w, "-sketch", "0x1", NULL) == BM_ERR_OP);
    assert(bm_image_count(w) == 1);
    assert(bm_flip(w) == BM_OK);
    assert(bm_width(w) == 20 && bm_height(w) == 16);

    /* 2. Bad argument. */
    const char *bad_arg[] = { "-resize", "abc" };
    assert(bm_wand_exec(w, 2, bad_arg) == BM_ERR_OP);
    assert(bm_image_count(w) == 1);
    assert(bm_apply_operator(w, "-resize", "abc", NULL) == BM_ERR_OP);
    assert(bm_image_count(w) == 1);
    assert(bm_resize(w, 16, 12) == BM_OK);
    assert(bm_width(w) == 16 && bm_height(w) == 12);

    /* Partial pipeline keeps completed steps before the failing operator. */
    const char *partial[] = { "-resize", "50%", "-sketch", "0x1" };
    assert(bm_wand_exec(w, 4, partial) == BM_ERR_OP);
    assert(bm_image_count(w) == 1);
    assert(bm_width(w) == 8 && bm_height(w) == 6);
    assert(bm_flop(w) == BM_OK);
    bm_free(w);

    /* 3. Failure on the second of several images. */
    bm_wand_t multi = bm_new();
    assert(multi != 0);
    const char *load_two[] = {
        "-size", "20x20", "gradient:red-blue",
        "-size", "10x10", "gradient:green-yellow"
    };
    assert(bm_wand_exec(multi, 6, load_two) == BM_OK);
    assert(bm_image_count(multi) == 2);

    const char *shave_fail[] = { "-shave", "8x8" };
    assert(bm_wand_exec(multi, 2, shave_fail) == BM_ERR_OP);
    assert(bm_image_count(multi) == 2);
    assert(bm_flip(multi) == BM_OK);
    assert(bm_image_count(multi) == 2);

    /* 4. Failing composite (invalid -geometry). */
    const char *bad_comp[] = { "-geometry", "abc", "-composite" };
    assert(bm_wand_exec(multi, 3, bad_comp) == BM_ERR_OP);
    assert(bm_image_count(multi) == 2);
    const char *fix_geo[] = { "-geometry", "+0+0", "-flip" };
    assert(bm_wand_exec(multi, 3, fix_geo) == BM_OK);
    assert(bm_image_count(multi) == 2);
    bm_free(multi);

    /* 5. Failure inside parentheses restores outer list and stack depth. */
    bm_wand_t par = bm_new();
    assert(par != 0);
    assert(bm_set_option(par, "-size", "12x10") == BM_OK);
    assert(bm_load_file(par, "gradient:red-blue") == BM_OK);
    assert(bm_image_count(par) == 1);

    const char *bad_paren[] = { "(", "+clone", "-sketch", "0x1", ")" };
    assert(bm_wand_exec(par, 5, bad_paren) == BM_ERR_OP);
    assert(bm_image_count(par) == 1);
    assert(bm_width(par) == 12 && bm_height(par) == 10);

    const char *unbalanced[] = { "(", "+clone" };
    assert(bm_wand_exec(par, 2, unbalanced) == BM_ERR_OP);
    assert(bm_image_count(par) == 1);

    const char *ok_paren[] = { "(", "+clone", "-negate", ")", "-append" };
    assert(bm_wand_exec(par, 5, ok_paren) == BM_OK);
    assert(bm_image_count(par) == 1);
    assert(bm_width(par) == 12 && bm_height(par) == 20);
    bm_free(par);
}

static void denied(bm_wand_t w, int rc) {
    char msg[512];
    assert(rc != BM_OK);
    assert(bm_last_error(w, msg, sizeof msg, NULL) == BM_OK);
    assert(strstr(msg, "not authorized"));
}

static void test_path_policy(void) {
    char dir[] = "/tmp/bm-policy-XXXXXX", policy[256], dest[256];
    assert(mkdtemp(dir));
    snprintf(policy, sizeof policy, "%s/policy.xml", dir);
    snprintf(dest, sizeof dest, "%s/new.png", dir);
    FILE *f = fopen(policy, "w");
    assert(f);
    fprintf(f, "<policymap><policy domain=\"resource\" name=\"time\" value=\"1\"/>"
               "<policy domain=\"path\" rights=\"none\" pattern=\"@*\"/>"
               "<policy domain=\"path\" rights=\"none\" pattern=\"*private*\"/>"
               "<policy domain=\"path\" rights=\"none\" pattern=\"%s/*\"/></policymap>", dir);
    assert(!fclose(f));
    assert(!setenv("MAGICK_CONFIGURE_PATH", dir, 1));
    bm_wand_t w = bm_new();
    assert(w);
    denied(w, bm_load_file(w, "label:@text"));
    denied(w, bm_load_file(w, "caption:@text"));
    assert(bm_load_file(w, "xc:red") == BM_OK);
    denied(w, bm_apply_operator(w, "-draw", "@commands", NULL));
    denied(w, bm_apply_operator(w, "-draw", "image over 0,0 0,0 'private.png'", NULL));
    denied(w, bm_apply_operator(w, "-draw", "font 'private.ttf' text 0,0 'x'", NULL));
    denied(w, bm_apply_operator(w, "-profile", "private.icc", NULL));
    denied(w, bm_save_file(w, dest));
    assert(access(dest, F_OK) != 0);
    assert(bm_clear(w) == BM_OK);
    sleep(1);
    const char *idle[] = {"xc:red"};
    assert(bm_wand_exec(w, 1, idle) == BM_OK);
    const char *args[] = {"private.png"};
    denied(w, bm_wand_exec(w, 1, args));
    const char *layers[] = {"-size", "1024x1024", "xc:red", "xc:blue"};
    assert(bm_clear(w) == BM_OK);
    assert(bm_wand_exec(w, 4, layers) == BM_OK);
    const char *flatten[] = {"-limit", "time", "1ms", "-flatten"};
    assert(bm_wand_exec(w, 4, flatten) == BM_ERR_OP);
    assert(bm_image_count(w) == 2);
    assert(bm_apply_operator(w, "-flatten", NULL, NULL) == BM_ERR_OP);
    assert(bm_image_count(w) == 2);
    const char *expired[] = {"-limit", "time", "0"};
    assert(bm_wand_exec(w, 3, expired) == BM_ERR_OP);
    bm_free(w);
    assert(!unlink(policy));
    assert(!rmdir(dir));
}

int main(void) {
    test_version_and_null_safety();
    test_rgba_encode_decode_and_transforms();
    test_file_io_and_bm_run();
    test_failed_operators_preserve_images();
    test_path_policy();
    printf("bloodmagick C FFI tests passed\n");
    return 0;
}
