#ifndef SDCP_READING_PROOF_H
#define SDCP_READING_PROOF_H
#include <stdint.h>

#define SDCP_READING_PIXELS 4096U
enum sdcp_reading_status { SDCP_READING_GAP, SDCP_READING_PRESENT, SDCP_READING_DIFFERENT, SDCP_READING_UNPROVEN };
/* Box is relative to this field. Paper is 0 for uniform, 1 for columns, 2 for rows. */
enum sdcp_reading_status sdcp_reading_match(const uint8_t *,unsigned,unsigned,const uint8_t *,unsigned,unsigned,
        int32_t box[4],uint8_t *paper);
#endif
