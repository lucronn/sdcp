/* Optional in-process equivalent of the two jpegtran commands used by pack.py. */
#include <stddef.h>
#include <turbojpeg.h>

int camera_transform(const unsigned char *src, size_t size, int optimize,
                     unsigned char **dst, size_t *out_size) {
    tjhandle h = tj3Init(TJINIT_TRANSFORM);
    if (!h) return -1;
    tjtransform identity = {0};
    int rc = tj3Set(h, TJPARAM_OPTIMIZE, optimize);
    if (!rc) rc = tj3Set(h, TJPARAM_RESTARTBLOCKS, optimize ? 0 : 1);
    if (!rc) rc = tj3Transform(h, src, size, 1, dst, out_size, &identity);
    tj3Destroy(h);
    return rc;
}

void camera_free(unsigned char *data) {
    tj3Free(data);
}
