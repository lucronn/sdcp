"""Read both save files and the complete organizer run from the selected Linux notebook."""
import argparse
import json
from pathlib import Path
import runpy


def read(path):
    return json.loads(path.read_bytes())


def check(study, repo):
    release = read(repo / "benchmarks/card-pairs/brief-faces/identity.json")
    build = read(study / "linux-build.json")
    return verify_stock_files(study / "stock", repo, release, build)


def verify_stock_files(folder, repo, release, build):
    stock = repo / "benchmarks/submission-output/public-roster"
    owner = stock / "owned-reader"
    api = runpy.run_path(str(owner / "verify.py"))
    notebook = read(folder / "notebook.json")
    assert notebook["sha256"] == release["candidate"] == build["notebook"]
    assert read(folder / "kit.json") == read(owner / "arm-linux/full/kit.json")
    assert read(folder / "provenance.json") == read(owner / "arm-linux/full/provenance.json")
    saves = {}
    for name, mount in (("save-competition","competitions/"), ("save-dataset",""), ("participant","competitions/")):
        entry = read(folder / name / "entry.json")
        assert entry["notebook_sha256"] == notebook["sha256"] and entry["agent_sha256"] == release["agent"]
        assert entry["cells"] == len(notebook["code_cells"]) and entry["compiled_helpers"] == release["native_helpers"]
        assert entry["sdk_path"] == f"/kaggle/input/{mount}generalist-gaming-agent/kaggle_evaluation/gga/gga_inference_server.py"
        if name.startswith("save-"):
            rows = api["audit_file"](folder / name / "submission.parquet")["rows"]
            assert rows == [{"game_id":"placeholder","score":0.0}]
            saves[name] = rows
    launch = read(folder / "launch.json")
    assert launch["exit_code"] == 0 and launch["options"] == ["--public-roster"]
    assert read(folder / "gateway/result.json") == {"Succeeded":True}
    system = read(folder / "machine.json")
    assert (system["architecture"],system["cpus_available"]) == ("aarch64",6)
    assert system["organizer_zip_sha256"] == build["organizer"]
    assert system["python"] == build["python"] and system["kernel"] == build["kernel"]
    result = api["games"](folder, read(stock / "games.json"))
    assert launch["wall_s"] >= result["gateway_wall_s"] > 0
    episodes = read(folder / "gateway/gga_run_details.json")["per_game_results"]
    by_game = {episode["game_id"]: episode for episode in episodes}
    for game in result["games"]:
        assert game["requested_s"] == 600 and game["scheduled_decisions"] == 2999
        episode = by_game[game["game"]]
        game["drawn_frames"] = (episode.get("picture_stats") or {}).get("drawn")
        if game["drawn_frames"] != game["scheduled_frames"]:
            game["problems"].append("organizer did not draw every scheduled frame")
        if game["browser_relaunches"] != 0 or game["input_timeouts"] != 0:
            game["problems"].append("browser restart or input timeout")
    result["qualified"] = result["participant"]["clean"] and all(not game["problems"] for game in result["games"])
    return dict(saves=saves, full=result)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path)
    cli.add_argument("repo", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    result = check(args.study.resolve(), args.repo.resolve())
    path = args.study / "stock-results.json"
    if args.record:
        path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    else:
        assert result == read(path)
    print(json.dumps(result, indent=2))
