"""Read each participant's result pictures without extracting the race directory."""

import json

from practice_pair import ROLES
from race_archives import members, verified_source
from cards import read_cards, result_frames


def target(name, links):
    seen = set()
    while name in links:
        if name in seen:
            raise ValueError(f"Cycle in archived hard links at {name}")
        seen.add(name)
        name = links[name]
    return name


def read_selected(source, names, load):
    """Read exactly the named regular members, including those preceding the journals."""
    if not names:
        return {}
    found = {}
    with members(source) as tar:
        for entry in tar:
            name = entry.name.removeprefix("./")
            if name in names and entry.isfile():
                with tar.extractfile(entry) as data:
                    found[name] = load(data)
    missing = names - found.keys()
    if missing:
        raise ValueError(f"Missing original archive member: {sorted(missing)[0]}")
    return found


def transitions(journal):
    return list(result_frames(map(json.loads, journal)))


def archived_cards(item, archive, road):
    journals = {role: f"{road}-{role}/turns.jsonl" for role in ROLES}
    journal_names = set(journals.values())
    links = {}
    frames = {}
    with verified_source(item, archive) as source:
        with members(source) as tar:
            for entry in tar:
                name = entry.name.removeprefix("./")
                if entry.islnk():
                    links[name] = entry.linkname.removeprefix("./")
                elif name in journal_names and entry.isfile():
                    with tar.extractfile(entry) as data:
                        frames[name] = transitions(data)

        journals = {role: target(name, links) for role, name in journals.items()}
        frames.update(read_selected(source, set(journals.values()) - frames.keys(), transitions))
        pictures = {
            role: {
                key: target(f"{road}-{role}/pictures/{key}.jpg", links)
                for _, key in frames[journal]
            }
            for role, journal in journals.items()
        }
        names = {name for paths in pictures.values() for name in paths.values()}
        originals = read_selected(source, names, lambda data: data.read())

    result = {}
    for role, journal in journals.items():
        paths = pictures[role]
        result[role] = read_cards(frames[journal], lambda key: originals[paths[key]])
    return result
