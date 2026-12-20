"""Stage the same opt-in evidence collector on either measured practice runner."""
import argparse
from pathlib import Path
import shutil


def update(source):
    def replace(before, after):
        nonlocal source
        if source.count(before) != 1:
            raise ValueError(f"Expected one practice runner site for {before!r}")
        source = source.replace(before, after)

    replace("        self.hash_frames = hash_frames",
            "        self.hash_frames = hash_frames\n        self.gap_pictures = None\n        self.previous_gap_picture = None")
    replace("        self.count += 1",
            "        if self.gap_pictures is not None:\n"
            "            self.gap_pictures.observe(self.previous_gap_picture, row, jpeg)\n"
            "            self.previous_gap_picture = row, jpeg\n        self.count += 1")
    replace("        self.thread.join()", "        self.thread.join()\n        self.previous_gap_picture = None")
    replace("reuse_tool_catalog=False, profile_rendering=False):",
            "reuse_tool_catalog=False, profile_rendering=False, gap_pictures=None):")
    replace("            observers[game_id] = self.current_observer",
            "            self.current_observer.gap_pictures = gap_pictures\n"
            "            observers[game_id] = self.current_observer")
    replace("    output.mkdir(parents=True)",
            "    picture_budget = getattr(args, 'gap_picture_bytes', 0)\n"
            "    if type(picture_budget) is not int or picture_budget < 0:\n"
            "        raise ValueError('Gap picture byte budget must be a nonnegative integer')\n"
            "    gap_pictures = None\n"
            "    if picture_budget:\n"
            "        from practice_gap_pictures import GapPictures\n"
            "        gap_pictures = GapPictures(output/'gap-pictures', picture_budget)\n"
            "    output.mkdir(parents=True)")
    replace("            if getattr(args, 'profile_rendering', False):",
            "            if gap_pictures is not None:\n"
            "                client_options['gap_pictures'] = gap_pictures\n"
            "            if getattr(args, 'profile_rendering', False):")
    replace("    details = read_json('gga_run_details.json')",
            "    if gap_pictures is not None:\n"
            "        write_json(output/'gap-pictures.json', gap_pictures.summary())\n"
            "    details = read_json('gga_run_details.json')")
    replace("        parser.add_argument('--hash-frames',",
            "        parser.add_argument('--gap-picture-bytes', type=int, default=0, metavar='BYTES',\n"
            "                            help='Keep the two delivered JPEGs around a missed turn within this run-wide byte budget.')\n"
            "        parser.add_argument('--hash-frames',")
    compile(source, "practice_notebook.py", "exec")
    return source


def stage(project, dest):
    dest.mkdir()
    for f in project.iterdir():
        if f.name in ("runs", "__pycache__", "practice_notebook.py", "practice_gap_pictures.py"):
            continue
        if f.is_file() or f.name in ("tests", ".venv"):
            (dest / f.name).symlink_to(f.resolve())
    runner = project / "practice_notebook.py"
    (dest / runner.name).write_text(update(runner.read_text()))
    shutil.copyfile(Path(__file__).with_name("practice_gap_pictures.py"), dest / "practice_gap_pictures.py")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    stage(args.project.resolve(), args.dest)
