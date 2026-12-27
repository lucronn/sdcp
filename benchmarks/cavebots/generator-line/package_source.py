"""Release the scheduled candidate as a source archive that rebuilds the played notebook."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def package(parent_archive, kit, generated_agent, output):
    pin = json.loads((HERE / "packages.json").read_bytes())["scheduled"]
    assert sha256(generated_agent.read_bytes()).hexdigest() == pin["agent"]
    packer = HERE.parents[1] / "flapping-gaps/court-and-opening/flap-window/build.py"
    parent = HERE.parent / "sampled-block-votes/dig-rows/nearby"
    assert sha256(parent_archive.read_bytes()).hexdigest() == json.loads((parent / "package.json").read_bytes())["source"]
    with tarfile.open(parent_archive) as archive:
        builder = archive.extractfile("build_submission.py").read().decode()
    # The evaluated notebooks serialize source characters directly as UTF-8.
    dump = "json.dumps(build_notebook(source), indent=1)"
    assert builder.count(dump) == 1
    with TemporaryDirectory() as temp:
        script = Path(temp) / "build_submission.py"
        script.write_text(builder.replace(dump, "json.dumps(build_notebook(source), ensure_ascii=False, indent=1)"))
        result = run_path(str(packer))["build"](
            parent_archive, kit, output, base=parent,
            updates={generated_agent: "agent.py", script: "build_submission.py"})
    assert result["notebook"] == pin["notebook"] and result["agent"] == pin["agent"]
    assert result["installed_tests"] == 994
    return result


if __name__ == "__main__":
    print(json.dumps(package(*[Path(p).resolve() for p in sys.argv[1:]]), indent=2))
