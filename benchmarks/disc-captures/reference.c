/* Iterative deepening for a fully observed Reversi board. Each call has its own budget. */
#include <stdint.h>
#include <stdlib.h>

typedef uint64_t Board;
#define FILE_A UINT64_C(0x0101010101010101)
#define FILE_H (FILE_A << 7)
#define CORNERS UINT64_C(0x8100000000000081)
#define EDGES UINT64_C(0xff818181818181ff)
enum { TABLE_SIZE = 32768, INF = 20000 };
enum bound { EXACT, LOWER, UPPER };

struct entry {
    Board own, other, move;
    int score, depth;
    enum bound bound;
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

static Board legal(Board own, Board other) {
    Board targets = 0;
    for (int d = 0; d < 8; ++d) {
        Board run = step(own, d) & other;
        for (int n = 0; n < 5; ++n) run |= step(run, d) & other;
        targets |= step(run, d);
    }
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

static int evaluate(Board own, Board other, Board moves) {
    Board empty = ~(own | other);
    Board unsafe = neighbors(CORNERS & empty);
    int material = count(empty) < 16 ? 2 : 0;
    return 145 * difference(own, other, CORNERS)
           - 39 * difference(own, other, unsafe)
           + 7 * difference(own, other, EDGES)
           + 14 * (count(moves) - count(legal(other, own)))
           - 7 * difference(own, other, neighbors(empty))
           + 4 * (count(empty & neighbors(other)) - count(empty & neighbors(own)))
           + material * (count(own) - count(other));
}

static struct entry *slot(struct search *s, Board own, Board other) {
    Board mixed = own * UINT64_C(0x9e3779b97f4a7c15) + other * UINT64_C(0xd1342543de82ef95);
    return &s->table[(mixed ^ (mixed >> 32)) & (TABLE_SIZE - 1)];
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
    if (entry->own == own && entry->other == other) {
        preferred = entry->move;
        if (entry->depth == depth && (entry->bound == EXACT ||
            (entry->bound == LOWER && entry->score >= beta) ||
            (entry->bound == UPPER && entry->score <= alpha))) {
            *choice = entry->move;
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
    Board danger = neighbors(CORNERS & ~(own | other));
    Board groups[] = {preferred, CORNERS, EDGES & ~danger, ~danger, UINT64_MAX};
    int best = -INF, start_alpha = alpha;
    Board best_move = 0;
    for (unsigned g = 0; g < sizeof(groups)/sizeof(groups[0]) && alpha < beta; ++g) {
        Board group = moves & groups[g];
        moves &= ~group;
        while (group) {
            Board move = first(group);
            group ^= move;
            Board changed = flips(move, own, other);
            int value = -search(s, other ^ changed, own | changed | move,
                                depth - 1, -beta, -alpha, &unused);
            if (s->stopped) return 0;
            if (value > best) { best = value; best_move = move; }
            if (value > alpha) alpha = value;
            if (alpha >= beta) break;
        }
    }
    *choice = best_move;
    *entry = (struct entry){own, other, best_move, best, depth,
                            best <= start_alpha ? UPPER : best >= beta ? LOWER : EXACT};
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
    Board corners = options & CORNERS;
    if (count(~(own | other)) > 14 && corners && corners == first(corners)) return corners;
    struct search s = {.table = calloc(TABLE_SIZE, sizeof(struct entry)), .budget = budget};
    if (!s.table) return 0;
    int empty = count(~(own | other));
    int limit = empty <= 14 ? empty : 8;
    for (int d = 1; d <= limit; ++d) {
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
