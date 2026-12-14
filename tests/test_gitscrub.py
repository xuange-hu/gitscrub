import json
import subprocess
import sys

from gitscrub import RULES, render_text, scan_git_log, scan_text


LOG = """commit abc1234def5678
diff --git a/cfg.py b/cfg.py
--- a/cfg.py
+++ b/cfg.py
@@ -0,0 +1,2 @@
+AWS_KEY = "AKIA1234567890ABCDEF"
+ok = True
commit 9999999aaaaaaa
diff --git a/cfg.py b/cfg.py
--- a/cfg.py
+++ b/cfg.py
@@ -1 +1 @@
-AWS_KEY = "AKIA1234567890ABCDEF"
+AWS_KEY = None
"""


def test_rules_have_evidence_patterns():
    assert len({r.id for r in RULES}) == len(RULES)
    assert all(r.pattern and r.severity for r in RULES)


def test_history_finds_secret_in_added_line():
    rep = scan_git_log(LOG)
    assert rep.commits_seen == 2
    assert any(f.rule == "GS001" and f.label == "AWS access key id" for f in rep.findings)
    assert rep.as_dict()["verdict"] == "HISTORY_DIRTY"
    assert all(f.commit == "abc1234def56" for f in rep.findings)


def test_removed_line_not_counted_as_present():
    rep = scan_git_log(LOG)
    assert not any(f.commit.startswith("9999999") for f in rep.findings)


def test_head_clean_does_not_prove_history_clean():
    rep = scan_text("AWS_KEY = None\n", "cfg.py")
    assert rep.findings == []
    assert "does NOT prove history is clean" in " ".join(rep.notes)


def test_empty_log_honest_note():
    rep = scan_git_log("")
    assert rep.findings == []
    assert "you provide" in " ".join(rep.notes)


def test_two_formats_same_verdict():
    rep = scan_git_log(LOG)
    data = rep.as_dict()
    text = render_text(rep)
    assert data["verdict"] in text
    for f in data["findings"]:
        assert f["rule"] in text and f["commit"] in text


def test_cli_demo_default_gate_fails(tmp_path):
    out = tmp_path / "demo"
    base = [sys.executable, "-m", "gitscrub", "demo", "--dir", str(out)]
    j = subprocess.run(base + ["--format", "json"], capture_output=True, text=True)
    assert j.returncode == 1  # default --fail-on high
    payload = json.loads(j.stdout)
    assert payload["verdict"] == "HISTORY_DIRTY"
    assert payload["finding_count"] >= 1
    none = subprocess.run([sys.executable, "-m", "gitscrub", "demo", "--dir", str(out / "d2"),
                           "--format", "text"], capture_output=True, text=True)
    assert none.returncode == 1
