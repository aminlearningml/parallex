"""Run with: python3 .claude/hooks/test_hooks.py"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS = Path(__file__).parent
GLOSSARY = HOOKS.parent.parent / "docs/glossary.md"


class HookTest(unittest.TestCase):
    """Each test runs the real scripts in a small throwaway repo, as Claude Code would."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name).resolve()
        self.git("init", "-q", "-b", "work")
        self.write(".gitignore", ".env\ndata/raw/\n")
        self.write("docs/glossary.md", GLOSSARY.read_text(encoding="utf-8"))

    def git(self, *args):
        subprocess.run(["git", "-C", self.repo, *args], check=True, capture_output=True)

    def write(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_script(self, script, **event):
        event = json.dumps({"cwd": str(self.repo), **event})
        result = subprocess.run([sys.executable, HOOKS / script], input=event, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout


class BeforeATool(HookTest):
    def run_hook(self, tool, **data):
        stdout = self.run_script("pre_tool_use.py", tool_name=tool, tool_input=data)
        if not stdout:
            return None, ""
        output = json.loads(stdout)["hookSpecificOutput"]
        return output["permissionDecision"], output["permissionDecisionReason"]

    def assert_commands(self, expected, rule, commands):
        for command in commands:
            with self.subTest(command=command):
                decision, reason = self.run_hook("Bash", command=command)
                self.assertEqual(decision, expected)
                self.assertIn(rule, reason)

    def test_merging_is_stopped(self):
        self.assert_commands("deny", "W8", [
            "gh pr merge 5 --squash",
            "cd /tmp && GH_TOKEN=x gh pr merge 5",
            "bash -c 'gh pr merge 5'",
            "gh api -X PUT repos/o/r/pulls/5/merge",
            "gh api repos/o/r/pulls/5/ccr/auto_merge -X PUT -f merge_method=squash",
            "gh api graphql -f query='mutation { mergePullRequest(input: {}) { clientMutationId } }'",
            "curl -X PUT https://api.github.com/repos/o/r/pulls/5/merge",
        ])
        self.assertEqual(self.run_hook("mcp__github__merge_pull_request")[0], "deny")

    def test_releasing_is_stopped(self):
        self.assert_commands("deny", "W7", [
            "gh release create v1",
            "gh api repos/o/r/releases -f tag_name=v1",
        ])

    def test_pushing_to_main_is_stopped(self):
        self.assert_commands("deny", "W1", [
            "git push origin main",
            "git push origin HEAD:main 2>&1 | tail -3",
            "git push -u origin +work:refs/heads/main",
            "git status\ngit push origin main",
            "git push --all",
        ])
        self.git("checkout", "-q", "-b", "main")
        self.assert_commands("deny", "W1", ["git push", "git push 2>&1", "git push origin HEAD"])

    def test_normal_work_is_allowed(self):
        self.assert_commands(None, "", [
            "git push -u origin work",
            "git push",
            "git commit -m 'Explain why git push origin main fails'",
            "git commit -F - <<'EOF'\nDon't run this:\ngh pr merge 5\nEOF",
            "git fetch origin main && git merge origin/main",
            "gh api repos/o/r/pulls/5/merge",
            "gh api repos/o/r/pulls -f title=Hello -f head=work -f base=main",
            "gh release list",
            "grep -rn 'gh pr merge' docs",
            "echo \"it's fine\" # don't worry",
        ])

    def test_ignored_files_stay_out_of_git(self):
        self.assert_commands("deny", ".gitignore", ["git add -f .env", "git add --force data/raw/a.txt"])
        self.assert_commands(None, "", ["git add .", "git commit -m ok"])
        self.write("data/raw/a.txt", "text")
        self.git("add", "-f", "data/raw/a.txt")
        self.assert_commands("deny", "data/raw/a.txt", ["git commit -m text", "git push origin work"])

    def test_stack_files_wait_for_the_stack_adr(self):
        new_file = {"file_path": str(self.repo / "app/package.json"), "content": "{}"}
        self.assertEqual(self.run_hook("Write", **new_file)[0], "deny")
        self.write("docs/adr/0003-stack.md", "- **Status:** Proposed\n")
        self.assertEqual(self.run_hook("Write", **new_file)[0], "deny")
        self.write("app/package.json", "{}")
        self.git("add", ".")
        self.assert_commands("deny", "W9", ["git commit -m app"])
        self.write("docs/adr/0003-stack.md", "- **Status:** Accepted\n")
        self.assertIsNone(self.run_hook("Write", **new_file)[0])
        self.assert_commands(None, "", ["git commit -m app"])

    def test_accepting_an_adr_asks_the_owner(self):
        self.write("docs/adr/0001-text.md", "# Text\n\n- **Status:** Proposed\n")
        path = str(self.repo / "docs/adr/0001-text.md")
        accept = {"file_path": path, "old_string": "Proposed", "new_string": "Accepted"}
        self.assertEqual(self.run_hook("Edit", **accept)[0], "ask")
        reword = {"file_path": path, "old_string": "# Text", "new_string": "# Text sources"}
        self.assertIsNone(self.run_hook("Edit", **reword)[0])
        template = "- **Status:** Proposed | Accepted | Superseded by ADR-YYYY\n"
        self.assertIsNone(self.run_hook("Write", file_path=path, content=template)[0])
        rfc = {"file_path": str(self.repo / "docs/rfcs/0001-x.md"), "content": "- **Status:** Approved\n"}
        self.assertEqual(self.run_hook("Write", **rfc)[0], "ask")

    def test_unreadable_input_is_an_error(self):
        """settings.json sets onFailure to "block", so an error stops the action."""
        result = subprocess.run([sys.executable, HOOKS / "pre_tool_use.py"], input="not json", capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)


class WhenTheOwnerWrites(HookTest):
    def test_agreed_meaning_is_added(self):
        note = self.run_script("user_prompt_submit.py", prompt="Pick ten Seeds and show the uncertainty")
        self.assertIn("anchor pair", note)
        self.assertIn("Confidence score", note)
        self.assertNotIn("Snapshot", note)

    def test_other_messages_get_nothing(self):
        self.assertEqual(self.run_script("user_prompt_submit.py", prompt="Fix the typo in the README"), "")


class AfterAFileChange(HookTest):
    def feedback(self, name, text):
        self.write(name, text)
        data = {"file_path": str(self.repo / name)}
        stdout = self.run_script("post_tool_use.py", tool_name="Write", tool_input=data)
        return json.loads(stdout)["reason"] if stdout else ""

    def test_status_must_be_in_the_glossary(self):
        self.assertIn("Proposed, Accepted, Superseded", self.feedback("docs/adr/0001-x.md", "- **Status:** Done\n"))
        self.assertIn("Draft, Approved, Implemented", self.feedback("docs/rfcs/0001-x.md", "No status\n"))
        self.assertEqual(self.feedback("docs/adr/0001-x.md", "- **Status:** Superseded by ADR-0002\n"), "")

    def test_retired_word_is_reported(self):
        self.assertIn("anchor pair", self.feedback("docs/data/x.md", "We start from seed ideas.\n"))
        self.assertEqual(self.feedback("docs/data/x.md", "We start from ideas and a snapshot.\n"), "")
        self.assertEqual(self.feedback("notes.md", "seed\n"), "")


if __name__ == "__main__":
    unittest.main()
