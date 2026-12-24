"""Run with: python3 .claude/hooks/test_hooks.py"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS = Path(__file__).parent
GLOSSARY = HOOKS.parent.parent / "docs/glossary.md"


def adr(number, status, related="none"):
    return f"# ADR-{number}: Title\n\n- **Status:** {status}\n- **Related ADRs:** {related}\n"


def rfc(number, status, related="none"):
    return adr(number, status, related).replace("# ADR", "# RFC")


class HookTest(unittest.TestCase):
    """Each test runs the real scripts in a small throwaway repo, as Claude Code would."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name).resolve()
        self.git("init", "-q", "-b", "work")
        self.write(".gitignore", ".env\ndata/raw/\n")
        (self.repo / ".claude").mkdir()
        self.write("docs/glossary.md", GLOSSARY.read_text(encoding="utf-8"))

    def git(self, *args):
        subprocess.run(["git", "-C", self.repo, *args], check=True, capture_output=True)

    def commit(self):
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "change")

    def commit_as_main(self):
        self.commit()
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")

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
        self.write("docs/adr/003-stack.md", "- **Status:** Proposed\n")
        self.assertEqual(self.run_hook("Write", **new_file)[0], "deny")
        self.write("app/package.json", "{}")
        self.git("add", ".")
        self.assert_commands("deny", "W9", ["git commit -m app"])
        self.write("docs/adr/003-stack.md", "- **Status:** Accepted\n")
        self.assertIsNone(self.run_hook("Write", **new_file)[0])
        self.assert_commands(None, "", ["git commit -m app"])

    def test_accepting_an_adr_asks_the_owner(self):
        self.write("docs/adr/001-text.md", adr("001", "Proposed"))
        path = str(self.repo / "docs/adr/001-text.md")
        accept = {"file_path": path, "old_string": "Proposed", "new_string": "Accepted"}
        self.assertEqual(self.run_hook("Edit", **accept)[0], "ask")
        reword = {"file_path": path, "old_string": "Title", "new_string": "Text sources"}
        self.assertIsNone(self.run_hook("Edit", **reword)[0])
        path = str(self.repo / "docs/rfcs/001-x.md")
        self.assertEqual(self.run_hook("Write", file_path=path, content=rfc("001", "Approved"))[0], "ask")

    def test_a_wrong_document_is_not_saved(self):
        self.write("docs/adr/002-method.md", adr("002", "Accepted"))
        for name, text, rule in [
            ("docs/adr/text.md", adr("001", "Proposed"), "W12"),
            ("docs/adr/0001-text.md", adr("0001", "Proposed"), "W12"),
            ("docs/adr/001-text.md", adr("004", "Proposed"), "W12"),
            ("docs/adr/001-text.md", adr("001", "Done"), "Proposed, Accepted, Superseded"),
            ("docs/rfcs/001-x.md", rfc("001", "Accepted"), "Draft, Approved, Implemented"),
            ("docs/adr/002-method.md", adr("002", "Proposed"), "W13"),
        ]:
            with self.subTest(name=name, rule=rule):
                decision, reason = self.run_hook("Write", file_path=str(self.repo / name), content=text)
                self.assertEqual(decision, "deny")
                self.assertIn(rule, reason)
        back = {"old_string": "Accepted", "new_string": "Proposed"}
        path = str(self.repo / "docs/adr/002-method.md")
        self.assertIn("W13", self.run_hook("Edit", file_path=path, **back)[1])

    def test_right_documents_and_the_template_are_saved(self):
        for name, text in [
            ("docs/adr/001-text.md", adr("001", "Proposed")),
            ("docs/rfcs/001-x.md", rfc("001", "Draft", "ADR-001")),
            ("docs/adr/000-template.md", adr("XXX", "Proposed | Accepted | Superseded by ADR-YYY")),
        ]:
            self.assertIsNone(self.run_hook("Write", file_path=str(self.repo / name), content=text)[0], name)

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

    def test_meanings_come_back_after_shortening(self):
        note = self.run_script("session_start.py", source="compact")
        self.assertIn("anchor pair", note)
        self.assertIn("Confidence score", note)

    def test_other_messages_get_nothing(self):
        self.assertEqual(self.run_script("user_prompt_submit.py", prompt="Fix the typo in the README"), "")


class AfterAFileChange(HookTest):
    def feedback(self, name, text):
        self.write(name, text)
        data = {"file_path": str(self.repo / name)}
        stdout = self.run_script("post_tool_use.py", tool_name="Write", tool_input=data)
        return json.loads(stdout)["reason"] if stdout else ""

    def test_retired_word_is_reported(self):
        self.assertIn("anchor pair", self.feedback("docs/data/x.md", "We start from seed ideas.\n"))
        self.assertEqual(self.feedback("docs/data/x.md", "We start from ideas and a snapshot.\n"), "")
        self.assertEqual(self.feedback("notes.md", "seed\n"), "")


class WhenClaudeFinishes(HookTest):
    def feedback(self, name, text):
        self.write(name, text)
        stdout = self.run_script("stop.py", stop_hook_active=False)
        return json.loads(stdout)["reason"] if stdout else ""

    def assert_problem(self, rule, name, text):
        self.assertIn(rule, self.feedback(name, text))

    def test_good_files_give_no_feedback(self):
        self.assertEqual(self.feedback("docs/adr/001-text.md", adr("001", "Accepted")), "")
        self.assertEqual(self.feedback("docs/adr/002-old.md", adr("002", "Superseded by ADR-001", "ADR-001")), "")
        self.assertEqual(self.feedback("docs/rfcs/001-x.md", rfc("001", "Approved", "ADR-001")), "")
        self.assertEqual(self.feedback("docs/00-roadmap.md", "- [x] **ADR-001:** Texts\n- [ ] **ADR-009:** Later\n"), "")

    def test_wrong_status_or_number(self):
        self.assert_problem("Proposed, Accepted, Superseded", "docs/adr/001-x.md", adr("001", "Done"))
        self.write("docs/adr/001-x.md", adr("001", "Proposed"))
        self.assert_problem("already used", "docs/adr/001-y.md", adr("001", "Proposed"))

    def test_link_to_an_adr_that_does_not_exist(self):
        self.assert_problem("ADR-099, which does not exist", "docs/rfcs/001-x.md", rfc("001", "Draft", "ADR-099"))
        self.assert_problem("ADR-098, which does not exist", "docs/adr/001-x.md", adr("001", "Superseded by ADR-098"))

    def test_links_in_a_circle(self):
        self.write("docs/adr/001-a.md", adr("001", "Proposed", "ADR-003"))
        self.write("docs/adr/002-b.md", adr("002", "Proposed", "ADR-001"))
        self.assert_problem("circle: ADR-001 -> ADR-003 -> ADR-002 -> ADR-001",
                            "docs/adr/003-c.md", adr("003", "Proposed", "ADR-002"))

    def test_rfc_waits_for_its_adrs(self):
        self.write("docs/adr/001-a.md", adr("001", "Accepted"))
        self.write("docs/adr/002-b.md", adr("002", "Proposed"))
        self.assert_problem("W15", "docs/rfcs/001-x.md", rfc("001", "Approved", "ADR-001, ADR-002"))
        self.assertEqual(self.feedback("docs/rfcs/001-x.md", rfc("001", "Draft", "ADR-001, ADR-002")), "")

    def test_roadmap_box_waits_for_its_adr(self):
        self.assert_problem("W16", "docs/00-roadmap.md", "- [x] **ADR-001:** Texts\n")
        self.write("docs/adr/001-a.md", adr("001", "Proposed"))
        self.assert_problem("W16", "docs/00-roadmap.md", "- [x] **ADR-001:** Texts\n")

    def test_only_a_changed_workflow_file_is_checked(self):
        self.write("docs/adr/001-a.md", adr("001", "Done"))
        self.commit_as_main()
        self.assertEqual(self.feedback("README.md", "Hello"), "")
        self.assert_problem("001-a.md", "docs/adr/002-b.md", adr("002", "Proposed"))

    def test_change_from_the_shell_is_seen_after_a_commit(self):
        self.write("docs/adr/001-a.md", adr("001", "Accepted"))
        self.commit_as_main()
        self.write("docs/adr/001-a.md", adr("001", "Proposed"))
        self.commit()
        self.assertIn("W13", self.run_script("stop.py", stop_hook_active=False))

    def test_second_try_never_loops(self):
        self.write("docs/adr/001-a.md", adr("001", "Done"))
        output = json.loads(self.run_script("stop.py", stop_hook_active=True))
        self.assertNotIn("decision", output)
        self.assertIn("001-a.md", output["systemMessage"])


class TheLog(HookTest):
    def lines(self):
        log = self.repo / ".claude/guardrails-log.jsonl"
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []

    def test_decisions_are_logged_without_the_command(self):
        data = {"command": "TOKEN=secret gh pr merge 5"}
        self.run_script("pre_tool_use.py", tool_name="Bash", tool_input=data, session_id="s1")
        self.run_script("pre_tool_use.py", tool_name="Bash", tool_input={"command": "ls"}, session_id="s1")
        self.write("docs/adr/001-a.md", adr("001", "Proposed"))
        self.run_script("stop.py", session_id="s1")
        self.assertEqual([(x["gate"], x["result"]) for x in self.lines()], [("gate 1", "deny"), ("gate 2", "pass")])
        self.assertEqual(self.lines()[0]["session"], "s1")
        self.assertEqual(self.lines()[1]["files"], ["docs/adr/001-a.md"])
        self.assertNotIn("secret", json.dumps(self.lines()))


class OnGitHub(HookTest):
    """GitHub compares the pull request with main, so a change made in the shell is seen too."""

    def check(self):
        command = [sys.executable, HOOKS / "workflow_rules.py", "--base", "main"]
        return subprocess.run(command, cwd=self.repo, capture_output=True, text=True)

    def test_status_that_went_back(self):
        self.assertNotEqual(self.check().returncode, 0)  # No main to compare with: fail, never skip.
        self.write("docs/adr/001-a.md", adr("001", "Accepted"))
        self.commit()
        self.git("branch", "main")
        self.assertEqual(self.check().returncode, 0, self.check().stdout)
        self.write("docs/adr/001-a.md", adr("001", "Proposed"))
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("W13", result.stdout)


if __name__ == "__main__":
    unittest.main()
