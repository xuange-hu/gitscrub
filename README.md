# gitscrub

[![ci](https://github.com/xuange-hu/gitscrub/actions/workflows/ci.yml/badge.svg)](https://github.com/xuange-hu/gitscrub/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)


**English** · [简体中文](README_CN.md)

> Credential leak / git forensics · zero dependencies · evidence-first · text and
> JSON come from the same `Report`

## What it answers

One question, and it is not the one `gitleaks` answers: **after you deleted the
key, is it actually gone from history?** `gitscrub` reads `git log --all -p`,
looks only at added lines, and reports what is still recoverable — so a line
that was deleted is not reported as a live secret, and a line that is still
reachable from any branch is not hidden behind "HEAD looks clean".

The verdict is one of two words, because that is the only thing a reviewer
needs to know: `HISTORY_CLEAN` or `HISTORY_DIRTY`.

## Why this exists

Deleting a key from `HEAD` does not delete it from history. `git filter-repo`
does, and then nobody verifies that it worked — the repository is usually
force-pushed and everyone moves on. The gap is not tooling for rewriting
history; it is a cheap, repeatable check that the rewrite did what it claimed.

That check has to be honest about its own limits: a secret that was never
committed is out of scope, and a secret that is still valid is a rotation
problem, not a scanning problem. Both are printed, not silently assumed away.

## Install

```bash
git clone https://github.com/xuange-hu/gitscrub
cd gitscrub
pip install -e .
gitscrub --help
```

No install needed if you would rather not: `python -m gitscrub` works from the
checkout.

## Three steps

```bash
python -m gitscrub demo --dir demo-out      # 1. a two-commit history, one dirty
python -m gitscrub history . --fail-on high # 2. audit a real repository, gate on it
python -m gitscrub demo --format json       # 3. same report, structured
```

Step 1 prints this (the commits are real, not placeholders):

```text
gitscrub report
  commits seen : 2
  verdict      : HISTORY_DIRTY
  findings     : 2
  [critical] GS003 GitHub personal token @ a1b2c3d4e5f6 config.py:1
             evidence: API_TOKEN = "ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcd"
  [medium  ] GS005 generic credential @ a1b2c3d4e5f6 config.py:1
             evidence: API_TOKEN = "ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcd"
  note: a secret in history remains recoverable even if HEAD is clean; rotate the credential
```

The second commit sets `API_TOKEN` to `None`. `HEAD` is clean. History is not.
That is the whole point of `HISTORY_DIRTY`.

`demo` prints and exits `0` — it is a demonstration, not a gate. Use
`history --fail-on high` when you want the build to break.

## Rules

| id | severity | what it matches |
| --- | --- | --- |
| GS001 | critical | AWS access key id (`AKIA…`) |
| GS002 | critical | `aws_secret_access_key = …` with 40 characters of key material |
| GS003 | critical | GitHub personal token (`ghp_` + 36) |
| GS004 | high | OpenAI-style key (`sk-` + 20 or more) |
| GS005 | medium | generic `password=`, `secret:`, `token=` with a quoted literal of 8+ characters |
| GS006 | critical | `-----BEGIN … PRIVATE KEY-----` block |

Every rule reports the commit, the file, the line and the exact bytes. A finding
you cannot re-check is a finding you have to trust.

## Text and JSON are the same report

`--format text` (default) is for a human; `--format json` is for a pipeline. Both
are rendered from one `Report` object, so the finding count and rule ids cannot
disagree — there is a test that asserts exactly that.

`--fail-on critical|high|medium|low|none` decides the exit code. `history`
defaults to `high` — a leaked `ghp_` token should break the build without any
flag being passed. A missing `--log` file exits `2` with one `error:` line. `demo` is forced to `none`: a demonstration that fails your
shell is a demonstration nobody runs twice.

## Configuration

`config/example.yaml` lists the tunable dimensions (paths to skip, entropy
threshold, allowlist). The tool itself has no dependencies; the file exists to
show what is adjustable without editing code.

## Verify it

```bash
PYTHONPATH=src python -m pytest -q -o addopts=
```

- every test passes (7 in this repository)
- text and JSON agree on finding count and rule ids
- the demo is reproducible in a clean directory and prints real evidence lines
- empty input must produce a visible note — "no findings" is not "safe"

## Design rules

1. **Evidence you can re-check.** Every conclusion carries a line number and the
   raw text that triggered it.
2. **Silence is failure.** With no hits the report states its own detection
   boundary instead of letting the reader infer "clean".
3. **Fail wide, not silent.** A parse error is an error with a message, not a
   swallowed exception and not a backtrace.

## Roadmap

Streaming scan over git plumbing instead of buffering `log -p`; bare-repository
support; a rotation ticket hook next to each finding.

## License

MIT · xuange-hu

## Same fleet

Single-purpose tools are useful alone and a process together:
[seclint](https://github.com/xuange-hu/seclint) dispatches files by name to ten
auditors (Dockerfile / compose / .env / TLS / sshd / sudoers / crontab / GitHub
Actions / secrets / image layers), merges their SARIF into one report, and marks
the lines where two engines that share no code object to the same line.

The rest: `entropy-lens` (entropy), `jwt-forensics` (JWT), `gitscrub` (secrets in
history), `constant-time-audit` (timing candidates), `blast-radius` (credential
reachability), `attest-chain` (claims vs artifacts), `policy-ce-engine`
(tool-call policies), `prompt-inject-lint` / `mnemovet` (injection patterns),
`sbom-poison-diff` (SBOM poisoning), `pqscope` (post-quantum migration),
`ctwatch` (new CT certificates), `bpfwarden` (eBPF static audit),
`workflowlint` (CI config).

Full index: [@xuange-hu](https://github.com/xuange-hu).