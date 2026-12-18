/* Reuse full-resolution filter results for the 1600 by 1000 contest board. */
enum { MAZE_W = 1600, MAZE_H = 1000, BOARD_W = 720, BOARD_H = 480,
       TILE_W = 24, COLUMNS = BOARD_W / TILE_W, RGB = 3, WEIGHT_BITS = 22 };

struct maze_kernel {
    unsigned first;
    unsigned weight[4];
};

static int maze_axis(struct maze_kernel *taps, int count, int input, float lo, float hi) {
    const double step = (double)(hi - lo) / count;
    const double inverse = 1.0 / step;
    for (int i = 0; i < count; ++i) {
        double center = lo + (i + 0.5) * step;
        int first = (int)(center - step + 0.5);
        int end = (int)(center + step + 0.5);
        if (first < 0 || first + 4 > input || end <= first || end > first + 4) return 0;
        double raw[4] = {0}, sum = 0.0;
        for (int x = first; x < end; ++x) {
            double offset = (x - center + 0.5) * inverse;
            double value = 1.0 - (offset < 0 ? -offset : offset);
            raw[x-first] = value > 0 ? value : 0;
            sum += raw[x-first];
        }
        taps[i].first = (unsigned)first;
        for (int k = 0; k < 4; ++k)
            taps[i].weight[k] = (unsigned)(0.5 + (raw[k] / sum) * (1u << WEIGHT_BITS));
    }
    return 1;
}

static void maze_horizontal(const unsigned char *source, unsigned char *output,
                            const struct maze_kernel *taps) {
    for (int x = 0; x < TILE_W; ++x) {
        const unsigned *w = taps[x].weight;
        const unsigned char *p = source + taps[x].first * RGB;
        for (int c = 0; c < RGB; ++c) {
            unsigned v = w[0]*p[c] + w[1]*p[RGB+c] + w[2]*p[2*RGB+c] + w[3]*p[3*RGB+c];
            *output++ = (unsigned char)((v + (1u << (WEIGHT_BITS-1))) >> WEIGHT_BITS);
        }
    }
}

static void maze_vertical(const unsigned char *rows, unsigned char *output, const unsigned *w) {
    const size_t stride = BOARD_W * RGB;
    for (int i = 0; i < TILE_W * RGB; ++i) {
        unsigned v = w[0]*rows[i] + w[1]*rows[stride+i] + w[2]*rows[2*stride+i] + w[3]*rows[3*stride+i];
        output[i] = (unsigned char)((v + (1u << (WEIGHT_BITS-1))) >> WEIGHT_BITS);
    }
}

int sdcp_maze_board_v1(const unsigned char *source, size_t source_bytes,
                       const unsigned char *previous, size_t previous_bytes,
                       unsigned char *horizontal, size_t horizontal_bytes,
                       unsigned char *board, size_t board_bytes) {
    if (!source || source_bytes != MAZE_W*MAZE_H*RGB ||
        (previous ? previous_bytes != source_bytes : previous_bytes != 0) ||
        !horizontal || horizontal_bytes != BOARD_W*MAZE_H*RGB ||
        !board || board_bytes != BOARD_W*BOARD_H*RGB) return 0;

    const double tile = MAZE_H / 22.0;
    const double left = (MAZE_W - 30*tile) / 2, top = (MAZE_H - 20*tile) / 2;
    struct maze_kernel xs[BOARD_W], ys[BOARD_H];
    if (!maze_axis(xs, BOARD_W, MAZE_W, (float)left, (float)(left + 30*tile)) ||
        !maze_axis(ys, BOARD_H, MAZE_H, (float)top, (float)(top + 20*tile))) return 0;

    const size_t row_start = xs[0].first * RGB;
    const size_t row_span = (xs[BOARD_W-1].first + 4) * RGB - row_start;
    const unsigned first_row = ys[0].first, end_row = ys[BOARD_H-1].first + 4;
    unsigned dirty[MAZE_H] = {0};
    for (unsigned y = first_row; y < end_row; ++y) {
        const unsigned char *row = source + (size_t)y * MAZE_W * RGB;
        const unsigned char *old = previous ? previous + (size_t)y * MAZE_W * RGB : NULL;
        if (old && !memcmp(row + row_start, old + row_start, row_span)) continue;
        for (int group = 0; group < COLUMNS; ++group) {
            int x = group * TILE_W;
            size_t start = xs[x].first * RGB;
            size_t bytes = (xs[x + TILE_W - 1].first + 4) * RGB - start;
            if (old && !memcmp(row + start, old + start, bytes)) continue;
            dirty[y] |= 1u << group;
            maze_horizontal(row, horizontal + ((size_t)y * BOARD_W + x) * RGB, xs + x);
        }
    }
    for (int y = 0; y < BOARD_H; ++y) {
        unsigned start = ys[y].first;
        unsigned changed = dirty[start] | dirty[start+1] | dirty[start+2] | dirty[start+3];
        if (!changed) continue;
        for (int group = 0; group < COLUMNS; ++group) {
            if (!(changed & (1u << group))) continue;
            int x = group * TILE_W;
            maze_vertical(horizontal + ((size_t)start * BOARD_W + x) * RGB,
                          board + ((size_t)y * BOARD_W + x) * RGB, ys[y].weight);
        }
    }
    return 1;
}
