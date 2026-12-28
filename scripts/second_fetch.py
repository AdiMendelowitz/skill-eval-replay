"""The files of the second dataset (docs/PREREG-2.md section 3): names and sizes, then the 120 reports.

  uv run python -m scripts.second_fetch --names
  uv run python -m scripts.second_fetch --download --rules-commit <sha>
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT/"out"/"second"/"raw"
FILES = ROOT/"data"/"second-dataset-files.json"
RULES_MD5 = "3ea4504a6ffb07eff9e7eacd99ac579f"
REPOSITORY = "ASSERT-KTH/agentic-evals-artifacts"
REVISION = "5db0c4b69382d160a313d7ceaded915398c63e13"
RUNS = range(10)
# number -> folder, and the paper's mean, lowest and highest run in percent
SETTINGS = {
    1: ("nano-agent-Qwen_Qwen3-32B", (16.4, 15.0, 17.2)),
    2: ("nano-agent-agentica-org_DeepSWE-Preview", (31.4, 28.8, 32.4)),
    3: ("nano-agent-mistral_devstral-2512", (63.5, 61.8, 65.0)),
    4: ("r2e-gym-Qwen_Qwen3-32B", (23.9, 21.4, 26.4)),
    5: ("r2e-gym-agentica-org__DeepSWE-preview", (34.4, 31.6, 37.0)),
    6: ("r2e-gym-mistral_devstral-2512", (34.9, 32.2, 37.0)),
    7: ("nano-agent-Qwen_Qwen3-32B-temp0", (16.4, 14.4, 18.0)),
    8: ("nano-agent-agentica-org_DeepSWE-Preview__temp0", (20.4, 18.2, 21.4)),
    9: ("nano-agent-mistral_devstral-2512__temp0", (63.8, 60.6, 66.6)),
    10: ("r2e-gym-Qwen_Qwen3-32B__temp0", (22.3, 19.8, 25.2)),
    11: ("r2e-gym-agentica-org__DeepSWE-preview__temp0", (19.2, 17.0, 21.6)),
    12: ("r2e-gym-mistral_devstral-2512__temp0", (35.4, 32.0, 37.8)),
}


def reports(paths):
    """The file rule. paths: "folder/run folder/file". Returns folder -> run number -> matching paths."""
    out = {folder: {run: [] for run in RUNS} for folder, _ in SETTINGS.values()}
    for path in sorted(paths):
        parts = path.split("/")
        if len(parts) != 3 or parts[0] not in out:
            continue
        number = re.search(r"(\d+)$", parts[1])
        name = re.search(r"(?:__run_(\d+)|\.run_(\d+)__preds\.jsonl)__[A-Za-z0-9]+\.json$", parts[2])
        if number and name and int(number[1]) == int(name[1] or name[2]) and int(number[1]) in RUNS:
            out[parts[0]][int(number[1])].append(path)
    return out


def listing(folder):
    """path -> size of every file in the folder, over all pages."""
    url = f"https://huggingface.co/api/datasets/{REPOSITORY}/tree/{REVISION}/{urllib.parse.quote(folder)}?recursive=true"
    out = {}
    while url:
        with urllib.request.urlopen(url, timeout=120) as response:
            out.update({i["path"]: i["size"] for i in json.load(response) if i["type"] == "file"})
            following = re.search(r'<([^>]+)>;\s*rel="next"', response.headers.get("Link") or "")
        url = following and following[1]
    return out


def survey():
    """The listing of all 12 folders: (path -> size, path of every report, whether all folders fit)."""
    sizes, chosen, fits = {}, [], True
    for number, (folder, _) in SETTINGS.items():
        found = listing(folder)
        runs = reports(found)[folder]
        one = [paths[0] for paths in runs.values() if len(paths) == 1]
        spans = f"{min(found[p] for p in one)} to {max(found[p] for p in one)} bytes" if one else "none"
        print(f"{number:>2} {folder:<48} runs with one report: {len(one):>2}   report size: {spans}", flush=True)
        for run, paths in runs.items():
            if len(paths) != 1:
                print(f"   run {run}: {len(paths)} reports {paths}")
        fits &= len(one) == len(RUNS) and max(found[p] for p in one) < 1_000_000
        sizes.update(found)
        chosen += one
    return sizes, chosen, fits


def holds_rules(commit):
    """Whether the commit holds the rules file byte for byte, at the root or under docs/."""
    for path in ("PREREG-2.md", "docs/PREREG-2.md"):
        shown = subprocess.run(["git", "-C", str(ROOT), "cat-file", "blob", f"{commit}:{path}"], capture_output=True)
        if shown.returncode == 0 and hashlib.md5(shown.stdout).hexdigest() == RULES_MD5:
            return True
    return False


def download(commit):
    if not holds_rules(commit):
        print(f"{commit} does not hold the rules file with md5 {RULES_MD5}: nothing downloaded", file=sys.stderr)
        return 2
    sizes, chosen, _ = survey()
    rows = []
    for path in chosen:
        url = f"https://huggingface.co/datasets/{REPOSITORY}/resolve/{REVISION}/{urllib.parse.quote(path)}"
        with urllib.request.urlopen(url, timeout=300) as response:
            raw = response.read()
        if len(raw) != sizes[path]:
            raise OSError(f"{path}: {len(raw)} bytes, listed {sizes[path]}")
        (RAW/path).parent.mkdir(parents=True, exist_ok=True)
        (RAW/path).write_bytes(raw)
        rows.append(dict(path=path, size=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
    document = dict(repository=REPOSITORY, revision=REVISION, rules_commit=commit, files=rows)
    FILES.write_text(json.dumps(document, indent=1)+"\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} reports, listed in {FILES}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser()
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--names", action="store_true")
    mode.add_argument("--download", action="store_true")
    p.add_argument("--rules-commit")
    a = p.parse_args(argv)
    if a.names:
        return 0 if survey()[2] else 1
    if not a.rules_commit:
        p.error("--download needs --rules-commit")
    return download(a.rules_commit)


if __name__ == "__main__":
    sys.exit(main())
