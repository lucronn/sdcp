/* Match the exact OCR label plane on a newly composed native field. */
#include "sdcp_reading_proof.h"
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

enum result { INVALID = -1, UNSUPPORTED = 0, EQUAL = 1, DIFFERENT = 2 };

struct proof {
    int box[4];
    int count[4];
    int minimum[4], maximum[4];
    int min_pixel[4], max_pixel[4];
    int contrary[2];
};

static int code(const uint8_t *rgb) {
    return ((int)rgb[0] << 16) | ((int)rgb[1] << 8) | (int)rgb[2];
}

static int channel(int color, int k) {
    return (color >> (16 - 8*k)) & 255;
}

static int strength(const uint8_t *color, const uint8_t *paper) {
    return abs(color[0]-paper[0])+abs(color[1]-paper[1])+abs(color[2]-paper[2]);
}

static int prepare(const uint8_t *raw, size_t length, int w, int h,
                   const uint8_t *source, size_t labels, int sw, int sh, struct proof *out) {
    if (!raw || !source || !out || w<1 || w>256 || h<1 || h>256 ||
        sw<1 || sw>248 || sh<1 || sh>248 || length!=(size_t)w*h*4 || labels!=(size_t)sw*sh)
        return INVALID;
    const uint8_t *paper = raw;
    int seen[766] = {0};
    int max_level = 0, colors = 0, marked = 0;
    int left=w, top=h, right=0, bottom=0;
    memset(out, 0, sizeof(*out));
    out->contrary[0]=out->contrary[1]=-1;
    for (int y=0; y<h; ++y) {
        for (int x=0; x<w; ++x) {
            const uint8_t *v=raw+4*(y*w+x);
            if (v[3]!=255) return INVALID;
            int d=strength(v,paper);
            if (!d) continue;
            if (x==0 || y==0 || x==w-1 || y==h-1) return UNSUPPORTED;
            int rgb=code(v)+1;
            if (seen[d] && seen[d]!=rgb) return UNSUPPORTED;
            if (!seen[d] && ++colors>255) return UNSUPPORTED;
            seen[d]=rgb;
            if (d>max_level) max_level=d;
            if (x<left) left=x;
            if (x>=right) right=x+1;
            if (y<top) top=y;
            if (y>=bottom) bottom=y+1;
            ++marked;
        }
    }
    if (colors<4 || marked<12 || right-left!=sw || bottom-top!=sh) return UNSUPPORTED;
    int previous=code(paper), far=seen[max_level]-1, directions[3], span=0;
    for (int c=0; c<3; ++c) {
        int delta=channel(far,c)-paper[c];
        directions[c]=(delta>0)-(delta<0);
        if (abs(delta)>span) span=abs(delta);
    }
    if (span<48) return UNSUPPORTED;
    for (int d=1; d<=max_level; ++d) {
        if (!seen[d]) continue;
        int current=seen[d]-1;
        for (int c=0; c<3; ++c) {
            int delta=channel(current,c)-channel(previous,c);
            if (delta*directions[c]<0 || (directions[c]==0 && delta!=0)) return UNSUPPORTED;
        }
        previous=current;
    }
    out->box[0]=left; out->box[1]=top; out->box[2]=sw; out->box[3]=sh;
    return EQUAL;
}

static int range_proof(const uint8_t *raw, size_t length, int w, int h,
                const uint8_t *source, size_t labels, int sw, int sh, struct proof *out) {
    int status=prepare(raw,length,w,h,source,labels,sw,sh,out);
    if (status!=EQUAL) return status;
    int left=out->box[0], top=out->box[1];
    for (int i=0; i<4; ++i) {
        out->minimum[i]=766; out->maximum[i]=-1;
        out->min_pixel[i]=out->max_pixel[i]=-1;
    }
    for (int y=0; y<sh; ++y) {
        for (int x=0; x<sw; ++x) {
            int p=(top+y)*w+left+x;
            int label=source[y*sw+x];
            if (label>4) return INVALID;
            int d=strength(raw+4*p,raw);
            if ((d==0)!=(label==0)) {
                out->contrary[0]=p;
                return DIFFERENT;
            }
            if (label==0) continue;
            int group=label-1;
            ++out->count[group];
            if (d<out->minimum[group]) { out->minimum[group]=d; out->min_pixel[group]=p; }
            if (d>out->maximum[group]) { out->maximum[group]=d; out->max_pixel[group]=p; }
        }
    }
    int prior=-1;
    for (int i=0; i<4; ++i) {
        if (out->count[i]==0) continue;
        if (prior>=0 && out->maximum[prior]>=out->minimum[i]) {
            out->contrary[0]=out->max_pixel[prior];
            out->contrary[1]=out->min_pixel[i];
            return DIFFERENT;
        }
        prior=i;
    }
    return EQUAL;
}

/* Called after the ordinary four-tone proof. A band must reach opposite
 * measured margins. All ink must sit on one contiguous observed paper. */
static const uint8_t *margin(const uint8_t *raw, int w, int k, int direction) {
    return raw+4*(direction==1 ? k : k*w);
}

static bool factor_paper(const uint8_t *raw,int w,int h,int direction,uint8_t *clean) {
    int edges=direction==1 ? w : h;
    int cuts[2], count=0;
    for (int k=1;k<edges;++k) {
        if (!memcmp(margin(raw,w,k-1,direction),margin(raw,w,k,direction),4)) continue;
        if (count==2) return false;
        cuts[count++]=k;
    }
    if (!count) return false;
    int ink_band=-1;
    const uint8_t *common=NULL;
    for (int y=0;y<h;++y) {
        for (int x=0;x<w;++x) {
            int k=direction==1 ? x : y;
            const uint8_t *paper=margin(raw,w,k,direction);
            const uint8_t *v=raw+4*(y*w+x);
            if (v[3]!=255) return false;
            if (!memcmp(v,paper,4)) continue;
            if (!x || !y || x==w-1 || y==h-1) return false;
            int group=(k>=cuts[0])+(count==2 && k>=cuts[1]);
            if (ink_band<0) { ink_band=group; common=paper; }
            if (group!=ink_band) return false;
        }
    }
    if (!common || (count==2 && ink_band!=1)) return false;
    for (int y=0;y<h;++y) {
        for (int x=0;x<w;++x) {
            int pos=4*(y*w+x);
            const uint8_t *v=raw+pos;
            const uint8_t *paper=margin(raw,w,direction==1?x:y,direction);
            memcpy(clean+pos,!memcmp(v,paper,4)?common:v,4);
        }
    }
    return true;
}

static int field_proof(const uint8_t *raw,size_t bytes,int w,int h,const uint8_t *labels,
        size_t len,int sw,int sh,struct proof *proof,uint8_t *paper_mode) {
    *paper_mode=0;
    int result=range_proof(raw,bytes,w,h,labels,len,sw,sh,proof);
    if (result!=UNSUPPORTED || w<3 || h<3 || bytes>4*SDCP_READING_PIXELS) return result;
    uint8_t clean[4*SDCP_READING_PIXELS];
    for (int direction=1;direction<=2;++direction) {
        if (!factor_paper(raw,w,h,direction,clean)) continue;
        result=range_proof(clean,bytes,w,h,labels,len,sw,sh,proof);
        if (result==EQUAL) *paper_mode=(uint8_t)direction;
        return result;
    }
    return UNSUPPORTED;
}

enum sdcp_reading_status sdcp_reading_match(const uint8_t *raw, unsigned w, unsigned h,
        const uint8_t *labels, unsigned sw, unsigned sh, int32_t box[4], uint8_t *paper_mode) {
    if (!box || !paper_mode) return SDCP_READING_UNPROVEN;
    memset(box,0,4*sizeof(*box));
    *paper_mode=0;
    if (!raw || !labels || !w || !h || !sw || !sh || w>256 || h>256 || sw>248 || sh>248 ||
            w*h>SDCP_READING_PIXELS || sw*sh>SDCP_READING_PIXELS) return SDCP_READING_UNPROVEN;
    struct proof proof;
    int result=field_proof(raw,(size_t)w*h*4,(int)w,(int)h,labels,(size_t)sw*sh,
            (int)sw,(int)sh,&proof,paper_mode);
    if (result==EQUAL) {
        for (unsigned i=0;i<4;++i) box[i]=proof.box[i];
        return SDCP_READING_PRESENT;
    }
    return result==DIFFERENT ? SDCP_READING_DIFFERENT : SDCP_READING_UNPROVEN;
}
