/* Compiled after the selected jpeg_rows.c to share its validated libjpeg error
 * handling, skip boundaries, and input checks. A history belongs to one reader. */
enum { IMAGE_W = 1600, IMAGE_H = 1000, MCU_H = 16, BANDS = (IMAGE_H + MCU_H - 1) / MCU_H,
       IMAGE_STRIDE = IMAGE_W * 3, IMAGE_BYTES = IMAGE_STRIDE * IMAGE_H };

struct band_history {
    /* The actual luma height is 125 blocks, chroma 63. Pad to an iMCU. */
    JBLOCK blocks[BANDS * ((IMAGE_W / 8) * 2 + (IMAGE_W / 16) * 2)];
    UINT16 quantizers[3][DCTSIZE2];
    int valid;
};

void *sdcp_band_history_new(void) { return calloc(1, sizeof(struct band_history)); }
void sdcp_band_history_free(void *state) { free(state); }

static int read_band_coefficients(struct jpeg_decompress_struct *codec, struct band_history *history,
                                  int prior, unsigned char changed[BANDS]) {
    while (!jpeg_input_complete(codec))
        if (jpeg_consume_input(codec) == JPEG_SUSPENDED) return 0;
    jvirt_barray_ptr *planes = jpeg_read_coefficients(codec);
    if (!planes) return 0;
    size_t pos = 0;
    for (int c = 0; c < 3; c++) {
        jpeg_component_info *channel = &codec->comp_info[c];
        const JQUANT_TBL *table = channel->quant_table;
        unsigned n = c == 0 ? 2 : 1;
        if (!table || channel->width_in_blocks != n * (IMAGE_W / 16) ||
            channel->height_in_blocks != (IMAGE_H * n + 15) / 16) return 0;
        size_t bytes = channel->width_in_blocks * sizeof(JBLOCK);
        if (!prior || memcmp(table->quantval, history->quantizers[c], sizeof(table->quantval))) {
            memset(changed, 1, BANDS);
            memcpy(history->quantizers[c], table->quantval, sizeof(table->quantval));
        }
        for (JDIMENSION y = 0; y < channel->height_in_blocks; y++) {
            JBLOCKARRAY rows = (*codec->mem->access_virt_barray)(
                (j_common_ptr)codec, planes[c], y, 1, FALSE);
            if (!prior || memcmp(rows[0], history->blocks + pos, bytes)) {
                unsigned band = y / n;
                changed[band] = 1;
                /* Vertical 4:2:0 upsampling blends across either adjacent band. */
                if (c && band) changed[band - 1] = 1;
                if (c && band + 1 < BANDS) changed[band + 1] = 1;
                memcpy(history->blocks + pos, rows[0], bytes);
            }
            pos += channel->width_in_blocks;
        }
    }
    return 1;
}

static int read_banded_frame(struct jpeg_decompress_struct *codec, struct band_history *history,
                             const unsigned char *jpeg, size_t bytes, const unsigned char *previous,
                             unsigned char *out, unsigned *reused) {
    jpeg_mem_src(codec, jpeg, bytes);
    if (jpeg_read_header(codec, TRUE) != JPEG_HEADER_OK || codec->image_width != IMAGE_W ||
        codec->image_height != IMAGE_H || codec->data_precision != 8 || codec->num_components != 3 ||
        codec->jpeg_color_space != JCS_YCbCr || codec->progressive_mode || codec->arith_code ||
        jpeg_has_multiple_scans(codec)) return 0;
    for (int c = 0; c < 3; c++) {
        unsigned n = c == 0 ? 2 : 1;
        if (codec->comp_info[c].h_samp_factor != (int)n || codec->comp_info[c].v_samp_factor != (int)n)
            return 0;
    }
    codec->buffered_image = TRUE;
    codec->out_color_space = JCS_RGB;
    if (!jpeg_start_decompress(codec) || codec->output_components != 3) return 0;
    unsigned char changed[BANDS] = {0}, scratch[IMAGE_STRIDE];
    if (!read_band_coefficients(codec, history, previous != NULL, changed) ||
        !jpeg_start_output(codec, codec->input_scan_number)) return 0;
    unsigned clean = 0;
    for (unsigned band = 0; band < BANDS; band++) {
        unsigned top = band * MCU_H;
        unsigned end = top + MCU_H < IMAGE_H ? top + MCU_H : IMAGE_H;
        if (!changed[band] && previous) {
            memcpy(out + top * IMAGE_STRIDE, previous + top * IMAGE_STRIDE, (end - top) * IMAGE_STRIDE);
            clean++;
            continue;
        }
        if (!advance_to(codec, top, MCU_H, scratch)) return 0;
        while (codec->output_scanline < end) {
            JSAMPROW row = out + codec->output_scanline * IMAGE_STRIDE;
            if (jpeg_read_scanlines(codec, &row, 1) != 1) return 0;
        }
    }
    if (!advance_to(codec, IMAGE_H, MCU_H, scratch) || !jpeg_finish_output(codec) ||
        !jpeg_finish_decompress(codec)) return 0;
    *reused = clean;
    return 1;
}

int sdcp_jpeg_banded_frame(void *opaque, const unsigned char *jpeg, size_t bytes,
                           const unsigned char *previous, size_t previous_bytes,
                           unsigned char *out, size_t capacity, unsigned *reused) {
    struct band_history *history = opaque;
    if (!history) return 0;
    int prior = history->valid;
    history->valid = 0;
    if (!complete_jpeg(jpeg, bytes) || !out || capacity != IMAGE_BYTES || !reused ||
        (previous ? previous_bytes != IMAGE_BYTES || previous == out : previous_bytes != 0)) return 0;
    struct reader *reader = calloc(1, sizeof(*reader));
    if (!reader) return 0;
    reader->codec.err = jpeg_std_error(&reader->errors.standard);
    reader->errors.standard.error_exit = fail;
    reader->errors.standard.emit_message = message;
    if (setjmp(reader->errors.recover) == 0) {
        jpeg_create_decompress(&reader->codec);
        history->valid = read_banded_frame(&reader->codec, history, jpeg, bytes,
                                           prior ? previous : NULL, out, reused);
    }
    jpeg_destroy_decompress(&reader->codec);
    free(reader);
    return history->valid;
}
