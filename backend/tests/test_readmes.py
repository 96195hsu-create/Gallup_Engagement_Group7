"""AGENTS.md "Repository layout": every folder has a README.md that names each of its files and subfolders."""

import subprocess
from pathlib import PurePosixPath

import config

# Tool folders are described in the root README; spec/design/README.md is a received document (kept as written).
SKIP_DIRS = {"spec/design"}


def test_every_folder_readme_lists_its_files():
    files = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                           cwd=config.REPO, capture_output=True, text=True).stdout.split()
    entries: dict[PurePosixPath, set[str]] = {}
    for f in map(PurePosixPath, files):
        if f.parts[0].startswith(".") or not (config.REPO / f).exists():
            continue
        child = f
        for parent in f.parents:
            entries.setdefault(parent, set()).add(child.name)
            child = parent
    problems = []
    for folder, names in sorted(entries.items()):
        if str(folder) in SKIP_DIRS:
            continue
        readme = config.REPO / folder / "README.md"
        if not readme.is_file():
            problems.append(f"{folder}/ has no README.md")
            continue
        text = readme.read_text()
        missing = sorted(n for n in names if n not in {"README.md", "__init__.py"} and n not in text)
        if missing:
            problems.append(f"{folder}/README.md does not mention {missing}")
    assert not problems, "\n".join(problems)
