"""Apply the preregistered primary timing, held-out fidelity and live acceptance criteria."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def qualify():
    def read(name):
        return json.loads((HERE/name).read_bytes())
    data = read("results.json")
    clocks = {h:read(h+"-live.json") for h in ("mac","ubuntu")}
    stock = {h:read(h+"-stock.json") for h in clocks}
    expected = read("builds.json")["tile"]["notebook"]
    checks = {}
    for host in ("mac","ubuntu"):
        cases = data[host]
        primary = cases["nov12"]
        original = primary["summaries"]["release"]
        trial = primary["summaries"]["tile"]
        checks[host+"_primary_clock"] = (primary["rounds"] == 4 and trial["decisions"] == 999
                and trial["cpu_saved_pct"] >= 10 and trial["p95_ms"] <= original["p95_ms"])
        checks[host+"_replay_fidelity"] = all(cases[c]["summaries"]["tile"]["matched"]
                and cases[c]["summaries"]["tile"]["actions"] == n
                and cases[c]["summaries"]["tile"]["decisions"] == n
                for c,n in (("nov12",999),("nov16",1199),("nov17",1199)))
        compared = clocks[host]
        checks[host+"_live_game"] = (compared["passed"] and compared["trial"]["notebook"] == expected
                and compared["parent"]["notebook"] == read("builds.json")["release"]["notebook"]
                and set(compared["matches"]) == {"jpeg","tool_and_parameters","hud","maze_tiles"}
                and all(n == 999 for n in compared["matches"].values()))
        checks[host+"_stock_games"] = stock[host]["passed"] and len(stock[host]["games"]) == 4
    checks["ubuntu_save_layouts"] = set(stock["ubuntu"]["save_layouts"]) == {"flat","nested"}
    return dict(notebook=expected,eligible=all(checks.values()),checks=checks)


if __name__ == "__main__":
    print(json.dumps(qualify(),indent=2))
