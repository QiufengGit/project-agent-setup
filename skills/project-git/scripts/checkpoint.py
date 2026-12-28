#!/usr/bin/env python3
"""Review workspace changes, or commit an explicit set of reviewed whole files.

Run at the target worktree root. No push, credential lookup, or content scan.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys


def git(*args):
    # Treat filenames like "results/[test].csv" as literal paths, including in commit.
    return subprocess.check_output(["git", "--literal-pathspecs", *args])


def pending():
    raw = git("--no-optional-locks", "status", "--porcelain=v1", "-z",
              "--no-renames", "--ignored=matching", "--untracked-files=all",
              "--ignore-submodules=none")
    return {os.fsdecode(row[3:]): row[:2].decode("ascii")
            for row in raw.split(b"\0") if row}


def disposition(name, status, limit):
    path = Path(name)
    parts = [p.lower() for p in path.parts]
    leaf = path.name.lower()
    if (parts == [".agents", "local.md"] or leaf.startswith(".env")
            or leaf in {"credentials", "credentials.json", "id_ed25519", "id_rsa", ".netrc", ".npmrc"}
            or leaf.endswith((".pem", ".key", ".pfx", ".p12"))
            or {".ssh", ".aws", ".gnupg"}.intersection(parts)):
        return "private"
    if status == "!!":
        return "ignored"
    if status not in {"??", " M", " D"}:
        return "index/conflict"
    if any((parent / ".git").exists() or parent.is_symlink()
           for parent in path.parents if parent != Path(".")):
        return "nested/link"
    if path.is_symlink() or (path / ".git").exists():
        return "nested/link"
    if path.is_dir() or name.endswith("/"):
        return "directory"
    if status == " D":
        return "delete"
    if not path.is_file():
        return "special"
    if {"__pycache__", ".pytest_cache", "node_modules", ".venv", ".cache"}.intersection(parts):
        return "cache"
    if path.stat().st_size >= limit:
        return "large"
    return "review"


def commit(message, paths):
    for marker in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge",
                   "rebase-apply", "sequencer", "BISECT_START"):
        if Path(os.fsdecode(git("rev-parse", "--git-path", marker)).rstrip("\n")).exists():
            raise ValueError("Git operation in progress: " + marker)
    git("symbolic-ref", "--quiet", "HEAD")
    if git("ls-files", "-u", "-z"):
        raise ValueError("Resolve existing conflicts separately.")
    # After a removal there may be no directory or symlink left to inspect.
    indexed = git("ls-files", "--stage", "-z", "--", *paths)
    if any(row.startswith((b"120000 ", b"160000 ")) for row in indexed.split(b"\0")):
        raise ValueError("Review symlinks and submodule pointers separately.")
    # Check identity before touching the index. Do not configure it here.
    git("var", "GIT_AUTHOR_IDENT")
    git("var", "GIT_COMMITTER_IDENT")
    git("add", "-A", "--", *paths)
    staged = git("diff", "--cached", "--no-renames", "--name-only", "-z", "--", *paths)
    if set(staged.split(b"\0")[:-1]) != {os.fsencode(p) for p in paths}:
        raise ValueError("Staged set differs from the selection. Inspect git status.")
    git("diff", "--cached", "--check", "--", *paths)
    if git("diff", "--name-only", "-z", "--", *paths):
        raise ValueError("Files changed during staging. Review again.")
    git("commit", "--only", "-m", message, "--", *paths)
    print("HEAD", git("rev-parse", "HEAD").decode().strip())
    changed = git("diff-tree", "--root", "--no-commit-id", "--no-renames",
                  "--name-only", "-r", "-z", "HEAD")
    if set(changed.split(b"\0")[:-1]) != {os.fsencode(p) for p in paths}:
        raise ValueError("Commit created with unexpected paths. Inspect HEAD before pushing.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--large-mib", type=int, default=50, help="review threshold (default 50 MiB)")
    parser.add_argument("--commit", metavar="MESSAGE", help="commit only the named files after review")
    parser.add_argument("files", nargs="*", help="exact paths relative to the worktree root")
    args = parser.parse_args()
    if args.large_mib <= 0:
        parser.error("use a positive size threshold")
    if args.commit is not None and (not args.commit.strip() or not args.files):
        parser.error("--commit needs a message and an explicit file list")
    if any(name in os.environ for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
                                           "GIT_COMMON_DIR")):
        parser.error("use a regular worktree without Git path overrides")
    top = Path(os.fsdecode(git("rev-parse", "--show-toplevel")).rstrip("\n"))
    if not top.samefile(Path.cwd()):
        parser.error("run at the target worktree root")
    changes = pending()
    paths = list(dict.fromkeys(Path(s).as_posix() for s in args.files))
    blocked = []
    for name in paths or sorted(changes):
        status = changes.get(name)
        kind = disposition(name, status, args.large_mib * 1024**2) if status else "not-pending"
        if kind not in {"review", "delete"}:
            blocked.append(name)
        print(f"{status or '--'}  {kind:16}  {name!r}")
    if paths and blocked:
        raise ValueError("Selection requires separate review. Nothing staged by this invocation.")
    if args.commit is not None:
        commit(args.commit, paths)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        if exc.output:
            sys.stderr.buffer.write(exc.output)
        sys.exit(f"Git command failed ({exc.returncode}). Inspect git status before retrying.")
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
