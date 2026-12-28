/* Iterative deepening for a fully observed Reversi board. Each call has its own budget. */
#include <stdint.h>
#include <stdlib.h>

typedef uint64_t Board;
#define FILE_A UINT64_C(0x0101010101010101)
#define FILE_H (FILE_A << 7)
#define CORNERS UINT64_C(0x8100000000000081)
#define EDGES UINT64_C(0xff818181818181ff)
enum { TABLE_SIZE = 65536, INF = 20000 };
enum bound { EXACT, LOWER, UPPER };

struct entry {
    Board own, other;
    int16_t score;
    uint8_t depth, bound, cell;
};

struct search {
    struct entry *table;
    unsigned nodes, budget;
    int stopped;
};

static int count(Board b) { return __builtin_popcountll(b); }
static Board first(Board b) { return b & -b; }

static Board step(Board b, int direction) {
    switch (direction) {
    case 0: return (b & ~FILE_H) << 1;
    case 1: return (b & ~FILE_A) >> 1;
    case 2: return b << 8;
    case 3: return b >> 8;
    case 4: return (b & ~FILE_H) << 9;
    case 5: return (b & ~FILE_A) >> 9;
    case 6: return (b & ~FILE_A) << 7;
    default: return (b & ~FILE_H) >> 7;
    }
}

/* Grow runs to two discs, then extend by two twice. For horizontal
   and diagonal axes the captured discs cannot lie on either side file. */
static inline Board axis(Board own, Board other, int shift) {
    Board forward = (own << shift) & other;
    Board back = (own >> shift) & other;
    forward |= (forward << shift) & other;
    back |= (back >> shift) & other;
    Board plus = other & (other << shift);
    Board minus = other & (other >> shift);
    for (int i = 0; i < 2; ++i) {
        forward |= (forward << (2 * shift)) & plus;
        back |= (back >> (2 * shift)) & minus;
    }
    return (forward << shift) | (back >> shift);
}

static Board legal(Board own, Board other) {
    Board inner = other & ~(FILE_A | FILE_H);
    Board targets = axis(own, inner, 1) | axis(own, inner, 7)
                  | axis(own, other, 8) | axis(own, inner, 9);
    return targets & ~(own | other);
}

static Board flips(Board move, Board own, Board other) {
    Board result = 0;
    for (int d = 0; d < 8; ++d) {
        Board next = step(move, d), run = 0;
        while (next & other) {
            run |= next;
            next = step(next, d);
        }
        if (next & own) result |= run;
    }
    return result;
}

static Board neighbors(Board b) {
    Board lateral = ((b & ~FILE_H) << 1) | ((b & ~FILE_A) >> 1);
    return lateral | ((b | lateral) << 8) | ((b | lateral) >> 8);
}

static int difference(Board own, Board other, Board zone) {
    return count(own & zone) - count(other & zone);
}

/* Edge discs anchored to a corner cannot be flipped. */
static int anchored(Board pieces) {
    Board stable = pieces & CORNERS;
    if (!stable) return 0;
    Board edge = pieces & EDGES;
    for (int i = 0; i < 6; ++i) {
        stable |= edge & (step(stable, 0) | step(stable, 1) | (stable << 8) | (stable >> 8));
    }
    return count(stable);
}

static int evaluate(Board own, Board other, Board moves) {
    Board empty = ~(own | other);
    Board unsafe = neighbors(CORNERS & empty);
    Board replies = legal(other, own);
    int late = count(empty) <= 18;
    return 120 * difference(own, other, CORNERS)
           + 22 * (anchored(own) - anchored(other))
           - 43 * difference(own, other, unsafe & ~EDGES)
           - 17 * difference(own, other, unsafe & EDGES)
           + 5 * difference(own, other, EDGES)
           + 15 * (count(moves) - count(replies))
           + 40 * (count(moves & CORNERS) - count(replies & CORNERS))
           - 6 * difference(own, other, neighbors(empty))
           + 5 * (count(empty & neighbors(other)) - count(empty & neighbors(own)))
           + (late ? 2 * (count(own) - count(other)) : 0);
}

static struct entry *slot(struct search *s, Board own, Board other) {
    Board mixed = own * UINT64_C(0x9e3779b97f4a7c15) + other * UINT64_C(0xd1342543de82ef95);
    return &s->table[(mixed ^ (mixed >> 32)) & (TABLE_SIZE - 1)];
}

struct candidate {
    Board move, captured;
    int priority;
};

/* Spend the extra move generation only where a cutoff saves a subtree. */
static int order_moves(struct candidate *list, Board moves, Board own, Board other,
                       Board danger, int depth) {
    int n = 0;
    while (moves) {
        Board move = first(moves);
        moves ^= move;
        int priority = (move & CORNERS) ? 80 : (move & danger) ? -12 : (move & EDGES) ? 4 : 0;
        Board captured = 0;
        if (depth >= 3) {
            captured = flips(move, own, other);
            Board replies = legal(other ^ captured, own | captured | move);
            priority -= 3 * count(replies) + 24 * count(replies & CORNERS);
        }
        int i = n++;
        while (i && priority > list[i - 1].priority) {
            list[i] = list[i - 1];
            --i;
        }
        list[i] = (struct candidate){move, captured, priority};
    }
    return n;
}

static int search(struct search *s, Board own, Board other, int depth, int alpha,
                  int beta, Board *choice) {
    if (s->nodes >= s->budget) {
        s->stopped = 1;
        return 0;
    }
    ++s->nodes;
    struct entry *entry = slot(s, own, other);
    Board preferred = 0;
    if (depth && entry->own == own && entry->other == other) {
        preferred = UINT64_C(1) << entry->cell;
        if (entry->depth == depth && (entry->bound == EXACT ||
            (entry->bound == LOWER && entry->score >= beta) ||
            (entry->bound == UPPER && entry->score <= alpha))) {
            *choice = preferred;
            return entry->score;
        }
    }
    Board moves = legal(own, other), unused = 0;
    if (!moves) {
        if (legal(other, own)) return -search(s, other, own, depth, -beta, -alpha, &unused);
        int margin = count(own) - count(other);
        return margin + (margin > 0 ? 10000 : margin < 0 ? -10000 : 0);
    }
    if (!depth) return evaluate(own, other, moves);
    struct candidate list[64];
    int n = 0;
    if (preferred) list[n++] = (struct candidate){preferred, 0, 0};
    int best = -INF, start_alpha = alpha;
    Board best_move = 0;
    for (int i = 0; ; ++i) {
        if (i == n) {
            if (!(moves & ~preferred)) break;
            Board danger = neighbors(CORNERS & ~(own | other));
            n += order_moves(list + n, moves & ~preferred, own, other, danger, depth);
            moves = 0;
        }
        Board move = list[i].move;
        Board changed = list[i].captured;
        if (!changed) changed = flips(move, own, other);
        Board mine = own | changed | move, theirs = other ^ changed;
        /* After the first child, a narrow probe usually proves the current
           principal variation holds. Re-search a possible improvement. */
        int window = i && depth > 1 ? alpha + 1 : beta;
        int value = -search(s, theirs, mine, depth - 1, -window, -alpha, &unused);
        if (s->stopped) return 0;
        if (window < beta && value > alpha && value < beta) {
            value = -search(s, theirs, mine, depth - 1, -beta, -alpha, &unused);
            if (s->stopped) return 0;
        }
        if (value > best) {
            best = value;
            best_move = move;
        }
        if (value > alpha) alpha = value;
        if (alpha >= beta) break;
    }
    *choice = best_move;
    enum bound kind = best <= start_alpha ? UPPER : best >= beta ? LOWER : EXACT;
    *entry = (struct entry){own, other, best, depth, kind, __builtin_ctzll(best_move)};
    return best;
}

Board sdcp_disc_choice_v1(Board own, Board other, unsigned budget, int *depth, unsigned *nodes) {
    *depth = 0;
    *nodes = 0;
    if (own & other || !budget) return 0;
    Board options = legal(own, other);
    if (!options) return 0;
    Board best = first(options);
    if (options == best) return best;
    if (budget > 450000) budget = 450000;
    struct search s = {.table = calloc(TABLE_SIZE, sizeof(struct entry)), .budget = budget};
    if (!s.table) return 0;
    int empty = count(~(own | other));
    /* Leave a deeper fallback for the larger endgames. Skip intermediate
       estimates so the terminal search can use the remaining budget. */
    int fallback = empty <= 13 ? 7 : 11;
    for (int d = 1; d <= empty; ++d) {
        if (empty <= 16 && d > fallback) d = empty;
        Board candidate = 0;
        search(&s, own, other, d, -INF, INF, &candidate);
        if (s.stopped) break;
        best = candidate;
        *depth = d;
    }
    *nodes = s.nodes;
    free(s.table);
    return best;
}
