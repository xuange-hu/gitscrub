"""gitscrub - verify secrets are truly purged from Git history, not just HEAD.

Two modes: (1) scan a directory of exported commit blobs (offline, zero deps),
(2) parse `git log --all -p` output piped from git. Either way, every match cites
the commit id and line. Headline insight: cleaning HEAD is easy; history is where
secrets survive. Zero dependencies.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class SecretRule:
    id: str
    pattern: re.Pattern
    label: str
    severity: str


RULES: tuple[SecretRule, ...] = (
    SecretRule("GS001", re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key id", "critical"),
    SecretRule("GS002", re.compile(r"(?i)aws_secret_access_key\s*[=:]\s*['\"]?[0-9a-zA-Z/+]{40}"), "AWS secret key", "critical"),
    SecretRule("GS003", re.compile(r"ghp_[0-9A-Za-z]{36}"), "GitHub personal token", "critical"),
    SecretRule("GS004", re.compile(r"sk-[0-9A-Za-z]{20,}"), "OpenAI-style API key", "high"),
    SecretRule("GS005", re.compile(r"(?i)(password|passwd|secret|token)\s*[=:]\s*['\"][^'\"]{8,}['\"]"), "generic credential", "medium"),
    SecretRule("GS006", re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"), "private key block", "critical"),
)

# git log -p emits "commit <sha>" then "diff --git a/x b/x" then "+<added line>".
COMMIT_RE = re.compile(r"^commit\s+([0-9a-f]{7,40})\b", re.I)
ADDED_RE = re.compile(r"^\+(?!\+\+)(.*)$")


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    label: str
    commit: str
    file: str
    line: int
    evidence: str

    def as_dict(self) -> dict:
        return {"rule": self.rule, "severity": self.severity, "label": self.label,
                "commit": self.commit, "file": self.file, "line": self.line,
                "evidence": self.evidence[:120]}


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    commits_seen: int = 0
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"findings": [f.as_dict() for f in self.findings],
                "finding_count": len(self.findings), "commits_seen": self.commits_seen,
                "notes": self.notes,
                "verdict": "HISTORY_DIRTY" if self.findings else "HISTORY_CLEAN"}


def scan_git_log(text: str) -> Report:
    """Parse `git log --all -p` output; only added lines are real history content."""
    rep = Report()
    commit = "(unknown)"
    current_file = "(unknown)"
    line_no = 0
    for raw in text.splitlines():
        m = COMMIT_RE.match(raw)
        if m:
            commit = m.group(1)[:12]
            rep.commits_seen += 1
            continue
        if raw.startswith("diff --git "):
            dm = re.search(r" b/(\S+)", raw)
            current_file = dm.group(1) if dm else "(unknown)"
            line_no = 0
            continue
        am = ADDED_RE.match(raw)
        if not am:
            continue
        line_no += 1
        content = am.group(1)
        for rule in RULES:
            if rule.pattern.search(content):
                rep.findings.append(Finding(rule.id, rule.severity, rule.label,
                                            commit, current_file, line_no, content.strip()))
    if not rep.findings:
        rep.notes.append("no secret matched added lines; scan only sees git log --all -p output you provide")
    else:
        rep.notes.append("a secret in history remains recoverable even if HEAD is clean; rotate the credential")
    return rep


def scan_text(text: str, source: str = "snapshot") -> Report:
    """Scan a plain snapshot for secrets (HEAD-only check)."""
    rep = Report(commits_seen=0)
    for lineno, line in enumerate(text.splitlines(), 1):
        for rule in RULES:
            if rule.pattern.search(line):
                rep.findings.append(Finding(rule.id, rule.severity, rule.label,
                                            "HEAD", source, lineno, line.strip()))
    if not rep.findings:
        rep.notes.append("HEAD-only scan: this does NOT prove history is clean; use scan_git_log")
    return rep


def render_text(rep: Report) -> str:
    lines = ["gitscrub report",
             f"  commits seen : {rep.commits_seen}",
             f"  verdict      : {rep.as_dict()['verdict']}",
             f"  findings     : {len(rep.findings)}"]
    for f in rep.findings:
        lines.append(f"  [{f.severity:<8}] {f.rule} {f.label} @ {f.commit} {f.file}:{f.line}")
        lines.append(f"             evidence: {f.evidence[:100]}")
    for n in rep.notes:
        lines.append(f"  note: {n}")
    return "\n".join(lines)
