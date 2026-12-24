/* The browser fills these bounded buffers with a selected field and a learned pattern. */
#include "sdcp_reading_proof.h"

static uint8_t pixels[4 * SDCP_READING_PIXELS];
static uint8_t labels[SDCP_READING_PIXELS];

uint8_t *field_pixels(void) { return pixels; }
uint8_t *word_pattern(void) { return labels; }

int match_word(unsigned width, unsigned height, unsigned word_width, unsigned word_height) {
    int32_t box[4];
    uint8_t paper;
    return sdcp_reading_match(pixels, width, height, labels, word_width, word_height, box, &paper);
}
