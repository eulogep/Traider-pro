#!/usr/bin/env python3
"""Look for the demo account's identifiers in the repository, its history and local logs. NEVER prints or stores a value.

    python3 mt5/secret_scan.py staged            # before a commit: exit 1 on any match in the staged changes
    python3 mt5/secret_scan.py tree [DIR ...]    # files on disk, git-ignored results included, .env excluded
    python3 mt5/secret_scan.py history           # every object of the local repository, commit messages, refs holding them
    python3 mt5/secret_scan.py all [DIR ...]     # tree + history, summary written to mt5/results/secret_scan.json

Values come from the current .env and from every version of .env in the history. They stay in memory only: the output names
the kind of identifier (login, password…), the file or the commit, and a count. File names are searched too, since MT5 puts the
account number in its default report names, and so is the inside of .xlsx files; a name holding a value is printed masked.
`MetaQuotes-Demo` and `MetaQuotes Ltd.` are public names, not secrets.
"""

from __future__ import annotations

import io
import json
import mmap
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_VALUES = {"MetaQuotes-Demo", "MetaQuotes Ltd."}
PUBLIC_KEYS = {"VITE_PUBLIC_BUILDER_KEY", "PING_MESSAGE"}
KINDS = ("investor", "password", "login", "server")
SKIP_DIRS = {".git", "node_modules", ".venv", "dist", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
MIN_LENGTH = 5
MAX_FILE = 2_000_000_000


def git(*args: str, check: bool = True) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=check).stdout


def kind_of(text: str) -> str:
    low = text.lower()
    return next((k for k in KINDS if k in low), "autre")


def candidates(text: str) -> list[tuple[str, str]]:
    """(kind, value) for every line that may hold an identifier. Comments and known public keys are left out."""
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        key, sep, value = s.partition("=") if "=" in s else s.partition(":")
        if key.strip() in PUBLIC_KEYS:
            continue
        value = (value if sep else key).strip().strip("'\"")
        if len(value) >= MIN_LENGTH and value not in PUBLIC_VALUES:
            out.append((kind_of(key), value))
    return out


def known_values() -> list[tuple[str, str]]:
    seen: dict[str, str] = {}
    env = ROOT / ".env"
    texts = [env.read_text(encoding="utf-8", errors="replace")] if env.exists() else []
    for commit in git("log", "--all", "--format=%H", "--", ".env").decode().split():
        blob = subprocess.run(["git", "show", f"{commit}:.env"], cwd=ROOT, capture_output=True, check=False)
        if blob.returncode == 0:
            texts.append(blob.stdout.decode("utf-8", errors="replace"))
    for text in texts:
        for kind, value in candidates(text):
            seen.setdefault(value, kind)
    return [(k, v) for v, k in seen.items()]


def patterns(values: list[tuple[str, str]]) -> list[tuple[str, re.Pattern[bytes]]]:
    """Each value in UTF-8 and UTF-16 (MT5 reports). Not inside a longer run of letters or digits: a chance match in a price is not a leak."""
    out = []
    for kind, value in values:
        for raw in (value.encode(), value.encode("utf-16-le")):
            edge = rb"(?<![0-9A-Za-z])", rb"(?![0-9A-Za-z])"
            out.append((kind, re.compile(edge[0] + re.escape(raw) + edge[1])))
    return out


def scan_bytes(data, pats) -> dict[str, int]:
    hits: dict[str, int] = {}
    for kind, pat in pats:
        n = sum(1 for _ in pat.finditer(data))
        if n:
            hits[kind] = hits.get(kind, 0) + n
    return hits


def scan_zip(path, pats) -> dict[str, int]:
    hits: dict[str, int] = {}
    try:
        with zipfile.ZipFile(path) as z:
            for member in z.namelist():
                for kind, n in scan_bytes(z.read(member), pats).items():
                    hits[kind] = hits.get(kind, 0) + n
    except (zipfile.BadZipFile, OSError):
        pass
    return hits


def masked(text: str, pats) -> str:
    raw = text.encode("utf-8", "surrogateescape")
    for _, pat in pats:
        raw = pat.sub(b"[MASQUE]", raw)
    return raw.decode("utf-8", "replace")


def scan_tree(dirs: list[Path], pats) -> tuple[list[dict], list[str], int]:
    found, skipped, count = [], [], 0
    for base in dirs:
        for folder, subdirs, files in os.walk(base):
            subdirs[:] = [d for d in subdirs if d not in SKIP_DIRS]
            for name in files:
                path = Path(folder) / name
                if name == ".env" or path.is_symlink() or not path.is_file():
                    continue
                size = path.stat().st_size
                if size > MAX_FILE:
                    skipped.append(str(path))
                    continue
                count += 1
                hits: dict[str, int] = {}
                if size:
                    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
                        hits = scan_bytes(data, pats)
                    if path.suffix.lower() in (".xlsx", ".zip"):
                        for kind, n in scan_zip(path, pats).items():
                            hits[kind] = hits.get(kind, 0) + n
                in_name = bool(scan_bytes(str(path).encode("utf-8", "surrogateescape"), pats))
                if hits or in_name:
                    found.append({"path": str(path), "hits": hits, "in_name": in_name})
    return found, skipped, count


def report_tree(found: list[dict], skipped: list[str], count: int) -> None:
    """Only what is safe to read on a screen: the values never reach this function, and a name holding one arrives masked by main()."""
    print(f"Fichiers lus : {count} ; avec correspondance : {len(found)} ; ignorés car trop gros : {len(skipped)}")
    for row in found:
        name = re.sub(r"(ReportTester-)[0-9]+", r"\1[MASQUE]", row["path"])
        print(f"  {row['hits']}{' dans le nom' if row.get('in_name') else ''}  {name}")


def scan_history(pats) -> dict:
    listing = git("cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype)").decode().splitlines()
    blobs = [ln.split()[0] for ln in listing if ln.endswith(" blob")]
    found = {}
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
        for sha in blobs:
            p.stdin.write(sha.encode() + b"\n")
            p.stdin.flush()
            size = int(p.stdout.readline().split()[2])
            data = p.stdout.read(size)
            p.stdout.read(1)
            hits = scan_bytes(data, pats)
            if data[:4] == b"PK\x03\x04":  # .xlsx and other zip containers hide their text
                for kind, n in scan_zip(io.BytesIO(data), pats).items():
                    hits[kind] = hits.get(kind, 0) + n
            if hits:
                found[sha] = hits
        p.stdin.close()
    records = []
    for sha, hits in found.items():
        commits = git("log", "--all", "--format=%h", f"--find-object={sha}").decode().split()
        paths = sorted({ln.split(" ", 1)[1] for ln in git("rev-list", "--all", "--objects").decode().splitlines() if ln.startswith(sha + " ") and " " in ln})
        records.append({"paths": paths, "commits": commits, "hits": hits, "refs": refs_holding(commits)})
    messages = git("log", "--all", "--format=%B")
    # file names of the whole history, masked: a value in a path is published as surely as in a file
    names = {ln.split(" ", 1)[1] for ln in git("rev-list", "--all", "--objects").decode("utf-8", "replace").splitlines() if " " in ln}
    leaked_names = sorted(masked(n, pats) for n in names if scan_bytes(n.encode("utf-8", "surrogateescape"), pats))
    return {"objects_scanned": len(blobs), "objects_with_match": records, "commit_messages": scan_bytes(messages, pats), "names_with_value": leaked_names}


def refs_holding(commits: list[str]) -> list[str]:
    refs: set[str] = set()
    for c in commits:
        refs |= set(git("for-each-ref", "--contains", c, "--format=%(refname:short)").decode().split())
    return sorted(refs)


def scan_staged(pats) -> dict[str, int]:
    added = b"\n".join(ln[1:] for ln in git("diff", "--cached", "--unified=0", "--text").splitlines() if ln.startswith(b"+") and not ln.startswith(b"+++"))
    return scan_bytes(added, pats)


def tracked_env() -> bool:
    return bool(git("ls-files", "--", ".env").strip())


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command not in ("staged", "tree", "history", "all"):
        sys.exit(__doc__)
    values = known_values()
    pats = patterns(values)
    print(f"Valeurs à rechercher : {len(values)} ({', '.join(sorted(k for k, _ in values)) or 'aucune'}). Aucune n'est affichée.")
    if command == "staged":
        staged_env = b".env\n" in b"\n" + git("diff", "--cached", "--name-only") or git("diff", "--cached", "--name-only").strip() == b".env"
        hits = scan_staged(pats)
        print(f"Index : {hits or 'aucune correspondance'} ; .env indexé : {'OUI' if staged_env else 'non'}")
        sys.exit(1 if hits or staged_env else 0)
    summary: dict = {"values": sorted(k for k, _ in values), "env_tracked": tracked_env()}
    if command in ("tree", "all"):
        dirs = [ROOT] + [Path(d) for d in sys.argv[2:]]
        found, skipped, count = scan_tree(dirs, pats)
        for row in found:
            row["path"] = masked(row["path"], pats)
        summary["tree"] = {"files_scanned": count, "matches": found, "skipped": skipped}
        report_tree(found, skipped, count)
    if command in ("history", "all"):
        h = scan_history(pats)
        summary["history"] = h
        print(f"Objets git lus : {h['objects_scanned']} ; avec correspondance : {len(h['objects_with_match'])} ; messages de commit : {h['commit_messages'] or 'aucune'} ; noms de fichiers : {h['names_with_value'] or 'aucun'}")
        for row in h["objects_with_match"]:
            print(f"  {row['hits']}  chemins {row['paths']}  commits {row['commits']}  refs {row['refs']}")
    if command == "all":
        out = ROOT / "mt5" / "results" / "secret_scan.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Résumé sans valeur : {out}")


if __name__ == "__main__":
    main()
