"""Local Git integration tests. No external server, real identity, or global config."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "skills" / "project-git" / "scripts" / "checkpoint.py"
STATE = ".agents/tasks/2026-01-02-study/state.md"
NOTE = ".agents/notes/implemented/process/2026-01-02-method.md"
REPORT = "results/2026-01-02-study/report.pdf"


class Workspace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.root = self.home / "workspace"
        self.root.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(HOME=str(self.home), XDG_CONFIG_HOME=str(self.home),
                        GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file",
                        GIT_TERMINAL_PROMPT="0")
        self.git("init", "-q")
        self.git("config", "user.name", "Workspace Test")
        self.git("config", "user.email", "workspace@example.invalid")

    def command(self, *args, ok=True, cwd=None):
        result = subprocess.run(args, cwd=cwd or self.root, env=self.env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.assertEqual(result.returncode == 0, ok,
                         f"{args}: {result.stdout}\n{result.stderr}")
        return result.stdout

    def git(self, *args, **kwargs):
        return self.command("git", *args, **kwargs)

    def tool(self, *args, **kwargs):
        return self.command(sys.executable, "-B", str(TOOL), *args, **kwargs)

    def save(self, subject, *files, **kwargs):
        return self.tool("--commit", subject, "--", *files, **kwargs)

    def put(self, name, value="content\n"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
        return path

    def test_versions_and_recovery(self):
        names = [STATE, NOTE, "AGENTS.md", ".agents/.gitignore", "results/README.md",
                 "scripts/README.md", ".agents/skills/example/SKILL.md"]
        for name in names:
            self.put(name)
        self.put(".agents/.gitignore", "/local.md\n")
        self.put(".agents/local.md")
        self.save("init: first project", *names)
        self.assertEqual(set(self.git("ls-files").splitlines()), set(names))
        self.put(REPORT, "first\n")
        self.put(STATE, "first release\n")
        self.save("results: first", REPORT, STATE)
        self.put(REPORT, "second\n")
        self.put(STATE, "second release\n")
        self.save("results: second", STATE, REPORT)
        self.assertEqual(self.git("show", "HEAD~:" + REPORT), "first\n")
        self.assertEqual(self.git("show", "HEAD:" + REPORT), "second\n")
        self.assertEqual(self.git("show", "HEAD:" + STATE), "second release\n")
        self.save("results: unchanged", REPORT, ok=False)
        self.assertEqual(self.git("rev-list", "--count", "HEAD").strip(), "3")

    def test_existing_staged_and_literal_paths(self):
        self.put("other.txt", "staged\n")
        self.git("add", "other.txt")
        self.put("other.txt", "unstaged\n")
        self.put("results/1.txt")
        selected = "results/[1].txt"
        self.put(selected)
        self.save("init: selected", selected)
        self.assertEqual(self.git("ls-tree", "-r", "--name-only", "HEAD").strip(), selected)
        self.assertEqual(self.git("show", ":other.txt"), "staged\n")
        self.assertEqual((self.root / "other.txt").read_text(), "unstaged\n")
        self.save("no mixed commit", "other.txt", "results/1.txt", ok=False)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "other.txt\n")
        target = "results/有 空格.md"
        (self.root / selected).rename(self.root / target)
        self.save("results: move", selected, target)
        self.assertEqual(self.git("show", "HEAD:" + target), "content\n")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "other.txt\n")

    def test_inspection_and_explicit_selection(self):
        self.put(".gitignore", ".agents/tasks/\nresults/\n")
        self.put(STATE)
        self.put(REPORT)
        self.put(NOTE)
        self.put("scripts/large.bin", "a" * (1024 * 1024))
        for name in [".agents/local.md", ".env", "secrets/private.key", "scripts/__pycache__/x"]:
            self.put(name)
            self.save("invalid", name, ok=False)
        audit = self.tool("--large-mib", "1")
        self.assertIn(".agents/tasks/", audit)
        self.assertIn("results/", audit)
        self.assertIn("large", audit)
        self.assertIn("private", audit)
        self.assertIn(NOTE, audit)
        self.tool("--large-mib", "1", "--commit", "blocked", "--", NOTE, "scripts/large.bin",
                  ok=False)
        for paths in [(), (".",), ("scripts",), (STATE,), (REPORT,), ("../outside",)]:
            self.save("invalid", *paths, ok=False)
        self.tool("--", NOTE)
        self.assertEqual(self.git("ls-files"), "")

    def test_nested_and_wrong_root(self):
        child = self.root / "code" / "lib"
        self.git("init", "-q", str(child))
        self.put("code/lib/file")
        self.put("code/README.md")
        self.tool(ok=False, cwd=child.parent)
        self.save("invalid", "code/lib", ok=False)
        self.save("invalid", "code/lib/file", ok=False)
        self.save("init: child reference", "code/README.md")
        self.assertNotIn("160000", self.git("ls-files", "--stage"))
        self.assertIn("file", self.git("status", "--short", cwd=child))
        self.git("checkout", "-q", "--detach")
        self.put("code/README.md", "changed\n")
        self.save("detached", "code/README.md", ok=False)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_removed_gitlink_and_ignored_local_file(self):
        self.put(".agents/.gitignore", "/local.md\n")
        self.put(STATE)
        self.put(NOTE)
        self.put(".agents/local.md")
        self.save("init: records", STATE, NOTE, ".agents/.gitignore")
        self.git("check-ignore", ".agents/local.md")
        self.git("check-ignore", "--no-index", STATE, NOTE, ok=False)
        sha = self.git("rev-parse", "HEAD").strip()
        self.git("update-index", "--add", "--cacheinfo", "160000," + sha + ",code/lib")
        self.git("commit", "-qm", "record existing gitlink")
        self.assertIn(" D code/lib", self.git("status", "--porcelain=v1"))
        self.save("do not drop gitlink", "code/lib", ok=False)
        self.assertIn("160000", self.git("ls-files", "--stage", "code/lib"))
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_scoped_push_and_annotated_tag(self):
        remote = self.home / "test.git"
        self.git("init", "-q", "--bare", str(remote))
        self.git("remote", "add", "lab", str(remote))
        self.put(NOTE)
        self.save("notes: initial", NOTE)
        self.git("tag", "-a", "private", "-m", "not published")
        self.git("config", "push.followTags", "true")
        self.assertFalse(self.git("ls-remote", "lab"))
        push = ["push", "--no-follow-tags", "--recurse-submodules=no", "lab"]
        self.git(*push, "HEAD:refs/heads/study")
        self.assertNotIn("private", self.git("ls-remote", "lab"))
        self.git("tag", "-a", "v1", "-m", "release")
        self.git(*push, "refs/tags/v1:refs/tags/v1")
        head = self.git("rev-parse", "HEAD").strip()
        for ref in ["refs/heads/study", "refs/tags/v1^{}"]:
            self.assertEqual(self.git("ls-remote", "lab", ref).split()[0], head)
        self.assertEqual(self.git("cat-file", "-t", "refs/tags/v1", cwd=remote).strip(), "tag")
        self.put(NOTE, "second\n")
        self.save("notes: next", NOTE)
        self.git(*push, "HEAD:refs/heads/study")
        self.git(*push, "HEAD~:refs/heads/study", ok=False)
        self.assertEqual(self.git("rev-parse", "HEAD"),
                         self.git("rev-parse", "refs/heads/study", cwd=remote))


if __name__ == "__main__":
    unittest.main()
