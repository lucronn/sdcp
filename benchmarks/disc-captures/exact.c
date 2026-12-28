/* Terminal disc margins only. A node limit interrupts a proof, never scores it. */
#include <stdint.h>
typedef uint64_t Mask;
enum { TABLE = 1 << 21, UNKNOWN = 100 };
struct proof {
    Mask mine, theirs;
    int8_t low, high, best;
};
static struct proof cache[TABLE];
static unsigned long long nodes, cap;
static int interrupted;

static inline Mask runs(Mask origin, Mask enemy, int delta) {
    Mask ray = (delta > 0 ? origin << delta : origin >> -delta) & enemy;
    for (int i = 0; i < 5; ++i)
        ray |= (delta > 0 ? ray << delta : ray >> -delta) & enemy;
    return ray;
}

static inline Mask axis(Mask mine, Mask enemy, int d) {
    return (runs(mine, enemy, d) << d) | (runs(mine, enemy, -d) >> d);
}

static Mask moves(Mask mine, Mask enemy) {
    Mask middle = enemy & UINT64_C(0x7e7e7e7e7e7e7e7e);
    return ~(mine | enemy) & (axis(mine, middle, 1) | axis(mine, middle, 7)
            | axis(mine, enemy, 8) | axis(mine, middle, 9));
}

static inline Mask capture(Mask tile, Mask mine, Mask enemy, int d) {
    Mask forward = runs(tile, enemy, d);
    Mask back = runs(tile, enemy, -d);
    return (((forward << d) & mine) ? forward : 0)
         | (((back >> d) & mine) ? back : 0);
}

static Mask flips(Mask tile, Mask mine, Mask enemy) {
    Mask middle = enemy & UINT64_C(0x7e7e7e7e7e7e7e7e);
    return capture(tile, mine, middle, 1) | capture(tile, mine, middle, 7)
         | capture(tile, mine, enemy, 8) | capture(tile, mine, middle, 9);
}

struct child {
    Mask mine, theirs;
    int priority, cell;
};

static struct proof *entry(Mask mine, Mask theirs) {
    Mask h = mine * UINT64_C(0x9e3779b185ebca87) ^ theirs * UINT64_C(0x165667b19e3779f9);
    return &cache[(h ^ (h >> 32)) & (TABLE - 1)];
}

static int solve(Mask mine, Mask theirs, int left, int alpha, int beta) {
    if (nodes >= cap) {
        interrupted = 1;
        return 0;
    }
    ++nodes;
    struct proof *slot = entry(mine, theirs);
    int pref = -1;
    if (left >= 4 && slot->mine == mine && slot->theirs == theirs) {
        if (slot->low == slot->high || slot->low >= beta) return slot->low;
        if (slot->high <= alpha) return slot->high;
        pref = slot->best;
    }
    Mask allowed = moves(mine, theirs);
    if (!allowed) {
        if (moves(theirs, mine)) return -solve(theirs, mine, left, -beta, -alpha);
        return __builtin_popcountll(mine) - __builtin_popcountll(theirs);
    }
    struct child list[64];
    int n = 0;
    const Mask corners = UINT64_C(0x8100000000000081);
    while (allowed) {
        Mask tile = allowed & -allowed;
        allowed ^= tile;
        int cell = __builtin_ctzll(tile);
        Mask captured = flips(tile, mine, theirs);
        Mask own = mine | captured | tile, other = theirs ^ captured;
        int priority = (cell == pref) * 128 + ((tile & corners) != 0) * 16;
        if (left >= 6) {
            Mask replies = moves(other, own);
            priority -= __builtin_popcountll(replies) + 6 * __builtin_popcountll(replies & corners);
        }
        int i = n++;
        while (i && list[i-1].priority < priority) {
            list[i] = list[i-1];
            --i;
        }
        list[i] = (struct child){own, other, priority, cell};
    }
    int start = alpha, best = -65, chosen = -1;
    for (int i = 0; i < n; ++i) {
        struct child c = list[i];
        int score = -solve(c.theirs, c.mine, left - 1, -beta, -alpha);
        if (interrupted) return 0;
        if (score > best) {
            best = score;
            chosen = c.cell;
        }
        if (best > alpha) alpha = best;
        if (alpha >= beta) break;
    }
    if (left >= 4)
        *slot = (struct proof){mine, theirs, best <= start ? -65 : best,
                              best >= beta ? 65 : best, chosen};
    return best;
}

int exact(Mask mine, Mask theirs, unsigned long long limit, unsigned long long *used, int *move) {
    cap = limit;
    interrupted = 0;
    nodes = 0;
    int left = __builtin_popcountll(~(mine | theirs));
    int result = solve(mine, theirs, left, -65, 65);
    *used = nodes;
    *move = left >= 4 ? entry(mine, theirs)->best : -1;
    return interrupted ? UNKNOWN : result;
}
