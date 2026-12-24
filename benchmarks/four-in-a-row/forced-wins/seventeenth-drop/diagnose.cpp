// Offline game referee for the original 7-by-6 development round.
#include <array>
#include <cstdint>
#include <iostream>
#include <unordered_map>

using Bits = std::uint64_t;
constexpr Bits bottom = (Bits(1)<<0)|(Bits(1)<<7)|(Bits(1)<<14)|(Bits(1)<<21)|(Bits(1)<<28)|(Bits(1)<<35)|(Bits(1)<<42);
constexpr Bits playable = bottom*63;
constexpr int order[] = {3,2,4,1,5,0,6};
struct Limit {};
struct Solver {
    int budget, visits=0;
    std::array<std::unordered_map<Bits,bool>,2> memo;
    explicit Solver(int limit):budget(limit) {}
    static Bits wins(Bits side, Bits empty) {
        Bits possible=0;
        for(int d : {1,6,7,8}) {
            auto ahead=(side<<d)&(side<<(2*d));
            auto behind=(side>>d)&(side>>(2*d));
            possible |= ahead & ((side<<(3*d)) | (side>>d));
            possible |= behind & ((side>>(3*d)) | (side<<d));
        }
        return possible&empty;
    }
    bool attainable(Bits mine, Bits other, bool win) {
        const auto board=mine|other, empty=playable^board;
        if(!empty) return !win;
        if(++visits > budget) throw Limit();
        auto& table=memo[win];
        const Bits key=mine+board;
        const auto entry=table.find(key);
        if(entry!=table.end())return entry->second;
        const auto drops=(board+bottom)&playable;
        if(drops&wins(mine,empty))return true;
        auto danger=wins(other,empty);
        auto blocks=drops&danger;
        if(blocks&(blocks-1))return false;
        auto allowed=(blocks?blocks:drops)&~(danger>>1);
        for(int col : order){
            auto disc=allowed&(Bits(63)<<(7*col));
            if(disc && !attainable(other,mine|disc,!win)){
                table.emplace(key,true);
                return true;
            }
        }
        table.emplace(key,false);
        return false;
    }
    int grade(Bits mine,Bits other,int column) {
        Bits occ=mine|other;
        auto disc=((occ+bottom)&playable)&(Bits(63)<<(7*column));
        if(!disc)return -3;
        if(wins(mine,playable^occ)&disc)return 1;
        if(!attainable(other,mine|disc,false))return 1;
        if(!attainable(other,mine|disc,true))return 0;
        return -1;
    }
};
int main(){
    Bits x,o;int ordinal,limit;
    while(std::cin>>ordinal>>x>>o>>limit) {
        std::cout<<ordinal;
        for(int c=0;c<7;++c) {
            Solver s(limit);
            try {int v=s.grade(x,o,c);std::cout<<" "<<v;}
            catch(const Limit&) {std::cout<<" ?";}
        }
        std::cout<<std::endl;
    }
}
