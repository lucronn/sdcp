// Offline 4x4 sliding-puzzle audit. Input is a known legal upper bound and the 16 pictured tiles.
#include <algorithm>
#include <array>
#include <cstdlib>
#include <iostream>
#include <vector>

using Board = std::array<int, 16>;

int distance(int cell, int goal) {
    return std::abs(cell / 4 - goal / 4) + std::abs(cell % 4 - goal % 4);
}

bool finish(Board& board, int blank, int previous, int remaining, int estimate,
            std::vector<int>& route) {
    if (estimate > remaining) return false;
    if (estimate == 0) return true;
    for (int cell : {blank - 4, blank + 4, blank - 1, blank + 1}) {
        if (cell < 0 || cell >= 16 || cell == previous || distance(blank, cell) != 1) continue;
        int goal = board[cell] - 1;
        int after = estimate - distance(cell, goal) + distance(blank, goal);
        std::swap(board[blank], board[cell]);
        route.push_back(cell);
        if (finish(board, cell, blank, remaining - 1, after, route)) return true;
        route.pop_back();
        std::swap(board[blank], board[cell]);
    }
    return false;
}

int main() {
    int upper;
    while (std::cin >> upper) {
        if (upper < 0) return 1;
        Board board;
        for (int& tile : board) {
            if (!(std::cin >> tile)) return 1;
        }
        Board sorted = board;
        std::sort(sorted.begin(), sorted.end());
        int estimate = 0;
        int blank = -1;
        for (int i = 0; i < 16; ++i) {
            if (sorted[i] != i) return 1;
            if (board[i] == 0) blank = i;
            else estimate += distance(i, board[i] - 1);
        }
        std::vector<int> route;
        // Each legal slide changes the sum of tile distances by exactly one.
        // Therefore any finish has the same length parity as the opening estimate.
        bool solved = false;
        for (int depth = estimate; depth <= upper; depth += 2) {
            if (finish(board, blank, -1, depth, estimate, route)) {
                solved = true;
                break;
            }
        }
        if (!solved) return 2;
        std::cout << route.size();
        for (int cell : route) std::cout << ' ' << cell;
        std::cout << '\n';
    }
}
