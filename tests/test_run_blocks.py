# SPDX-License-Identifier: Apache-2.0
"""Run the real `run:` blocks of the catalog's workflows against a fake `gh`.

Each case takes the script straight out of the workflow file (so the test cannot drift
from what runs), sets the environment GitHub would set, puts a fake `gh` first in PATH
that records its arguments, and checks what the script decided. Linux and bash only,
like the runners: `uv run --with ruamel.yaml --with pytest pytest tests`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from ruamel.yaml import YAML

ROOT = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")
pytestmark = pytest.mark.skipif(BASH is None or os.name == "nt", reason="needs Linux bash, as on runners")
CATALOG = "GregoireF/actionshelf-catalog"


def run_block(workflow: str, job: str, step_name: str) -> str:
    data = YAML(typ="safe").load((ROOT / ".github" / "workflows" / workflow).read_text(encoding="utf-8"))
    for step in data["jobs"][job]["steps"]:
        if step.get("name") == step_name:
            return step["run"]
    raise KeyError(step_name)


def execute(script: str, env: dict[str, str], tmp: Path, gh_stdout: str = "") -> tuple[int, list[list[str]], str]:
    """Run *script* with a fake gh; return (status, gh calls, stdout)."""
    bindir = tmp / "bin"
    bindir.mkdir(exist_ok=True)
    log = tmp / "gh.log"
    (tmp / "gh.out").write_text(gh_stdout, encoding="utf-8")
    fake = bindir / "gh"
    fake.write_text(
        '#!/usr/bin/env bash\nprintf "%s\\0" "$@" >> "$GH_LOG"; printf "\\n" >> "$GH_LOG"; cat "$GH_OUT"\n',
        encoding="utf-8",
    )
    fake.chmod(0o755)
    full = {"PATH": f"{bindir}:{os.environ['PATH']}", "GH_LOG": str(log), "GH_OUT": str(tmp / "gh.out"), **env}
    done = subprocess.run([BASH, "-e", "-c", script], env=full, capture_output=True, text=True, check=False)  # noqa: S603
    calls = [line.split("\0")[:-1] for line in log.read_text().splitlines()] if log.exists() else []
    return done.returncode, calls, done.stdout + done.stderr


AUTOMERGE = dict(GH_TOKEN="t", PR_URL="https://github.com/o/r/pull/1", ALLOWED="patch,minor", ALWAYS=CATALOG)


@pytest.mark.parametrize(
    ("names", "update", "maintainers", "merged"),
    [
        ("lodash", "version-update:semver-patch", "false", True),
        ("lodash", "version-update:semver-major", "false", False),
        (f"{CATALOG}/.github/workflows/zizmor.yml", "version-update:semver-major", "false", True),
        (f"{CATALOG}-evil", "version-update:semver-major", "false", False),  # lookalike name
        (f"{CATALOG}, lodash", "version-update:semver-major", "false", False),  # mixed group
        ("lodash", "version-update:semver-patch", "true", False),  # maintainers changed
    ],
)
def test_automerge_decision(tmp_path, names, update, maintainers, merged):
    script = run_block("dependabot-automerge.yml", "automerge", "merge when allowed")
    env = {**AUTOMERGE, "NAMES": names, "UPDATE_TYPE": update, "MAINTAINERS_CHANGED": maintainers}
    status, calls, out = execute(script, env, tmp_path)
    assert status == 0, out
    assert (["pr", "merge", "--auto", "--squash", AUTOMERGE["PR_URL"]] in calls) is merged


def test_disarm_turns_auto_merge_off_and_says_who(tmp_path):
    script = run_block("dependabot-automerge.yml", "disarm", "turn auto-merge off")
    status, calls, out = execute(script, {"GH_TOKEN": "t", "PR_URL": "u", "SENDER": "mallory"}, tmp_path)
    assert status == 0, out
    assert calls[0] == ["pr", "merge", "--disable-auto", "u"]
    assert calls[1][:3] == ["pr", "comment", "u"]
    assert "@mallory" in calls[1][4]


@pytest.mark.parametrize(
    ("labels", "ok"),
    [
        ({"added": ["kind/feat", "size/M"], "removed": ["size/S"]}, True),
        ({"added": ["kind/feat --repo evil/x"]}, False),
        ({"added": ["$(id)"]}, False),
        ({"added": ["size/M;rm -rf /"]}, False),
    ],
)
def test_pr_labels_lets_only_plain_names_through(tmp_path, labels, ok):
    script = run_block("pr-labels.yml", "compute", "compute the labels")
    out_file = tmp_path / "out"
    env = {"GH_TOKEN": "t", "PR": "7", "RUNNER_TEMP": str(tmp_path), "GITHUB_OUTPUT": str(out_file)}
    # `ship` stands in for the real tool: it prints the JSON ship would print.
    (tmp_path / "bin").mkdir()
    ship = tmp_path / "bin" / "ship"
    ship.write_text(f"#!/usr/bin/env bash\ncat <<'EOF'\n{json.dumps(labels)}\nEOF\n", encoding="utf-8")
    ship.chmod(0o755)
    status, _, out = execute(script, env, tmp_path)
    assert (status == 0) is ok, out
    if ok:
        assert out_file.read_text() == "added=kind/feat,size/M,\nremoved=size/S,\n"


def test_heal_retries_once_then_reports_then_closes(tmp_path):
    script = run_block("heal.yml", "heal", "retry, report or close")
    base = {"GH_TOKEN": "t", "GH_REPO": "o/r", "NAME": "ci", "RUN_ID": "42", "URL": "u"}
    cases = {
        "first failure": ({"CONCLUSION": "failure", "ATTEMPT": "1"}, ""),
        "second failure": ({"CONCLUSION": "failure", "ATTEMPT": "2"}, ""),
        "green again": ({"CONCLUSION": "success", "ATTEMPT": "1"}, "17\n"),  # gh finds issue #17
    }
    calls = {}
    for i, (label, (extra, gh_out)) in enumerate(cases.items()):
        work = tmp_path / str(i)
        work.mkdir()
        status, calls[label], out = execute(script, {**base, **extra}, work, gh_stdout=gh_out)
        assert status == 0, out
    assert ["run", "rerun", "42", "--failed"] in calls["first failure"]
    assert any(c[:2] == ["issue", "create"] for c in calls["second failure"])
    assert any(c[:3] == ["issue", "close", "17"] for c in calls["green again"])


def test_provenance_verifies_every_file_against_signer_commit_and_sbom_type(tmp_path):
    script = run_block("release-provenance.yml", "attest", "verify")
    work = tmp_path / "ws"
    (work / "dist").mkdir(parents=True)
    for name in ("tool_linux.tar.gz", "tool_windows.zip"):
        (work / "dist" / name).write_text("x", encoding="utf-8")
    sbom = tmp_path / "sbom.spdx.json"
    sbom.write_text(json.dumps({"spdxVersion": "SPDX-2.3", "SPDXID": "SPDXRef-DOCUMENT"}), encoding="utf-8")
    summary = tmp_path / "summary.md"
    signer = "GregoireF/actionshelf-catalog/.github/workflows/release-provenance.yml"
    env = {
        "GH_TOKEN": "t",
        "SUBJECTS": "dist/*",
        "SIGNER": signer,
        "SBOM": str(sbom),
        "GITHUB_REPOSITORY": "o/r",
        "GITHUB_SHA": "a" * 40,
        "GITHUB_STEP_SUMMARY": str(summary),
    }
    status, calls, out = execute(f'cd "{work}"\n' + script, env, tmp_path)
    assert status == 0, out
    assert len(calls) == 4  # provenance and SBOM, for each of the two files
    for call in calls:
        assert call[:2] == ["attestation", "verify"]
        assert ["--signer-workflow", signer] == call[call.index("--signer-workflow") : call.index("--signer-workflow") + 2]
        assert "--deny-self-hosted-runners" in call
        assert call[call.index("--source-digest") + 1] == "a" * 40
    assert sum("https://spdx.dev/Document/v2.3" in c for c in calls) == 2
    assert "gh attestation verify tool_linux.tar.gz" in summary.read_text(encoding="utf-8")


def test_provenance_fails_when_no_file_matches(tmp_path):
    script = run_block("release-provenance.yml", "attest", "verify")
    env = {"GH_TOKEN": "t", "SUBJECTS": "dist/*", "SIGNER": "s", "SBOM": "", "GITHUB_REPOSITORY": "o/r",
           "GITHUB_SHA": "a" * 40, "GITHUB_STEP_SUMMARY": str(tmp_path / "s.md")}
    status, calls, out = execute(f'cd "{tmp_path}"\n' + script, env, tmp_path)
    assert status != 0
    assert "no file matches" in out
    assert calls == []


def test_license_headers_passes_args_as_words_without_globbing_or_code(tmp_path):
    script = run_block("license-headers.yml", "headers", "check headers")
    work = tmp_path / "ws"
    (work / "docs").mkdir(parents=True)
    (work / "docs" / "a.md").write_text("x", encoding="utf-8")  # a glob would expand to this
    log = tmp_path / "argv"
    fake = tmp_path / "addlicense"
    fake.write_text(f'#!/usr/bin/env bash\nprintf "%s\\n" "$@" > "{log}"\n', encoding="utf-8")
    fake.chmod(0o755)
    args = "--check --ignore **/*.md,tests/fixtures/** $(touch pwned) ."
    status, _, out = execute(f'cd "{work}"\n' + script, {"RUNNER_TEMP": str(tmp_path), "ARGS": args}, tmp_path)
    assert status == 0, out
    assert log.read_text().splitlines() == ["--check", "--ignore", "**/*.md,tests/fixtures/**", "$(touch", "pwned)", "."]
    assert not (work / "pwned").exists()


def test_license_headers_skips_the_files_actionshelf_generates(tmp_path):
    script = run_block("license-headers.yml", "headers", "check headers")
    work = tmp_path / "ws"
    wf = work / ".github" / "workflows"
    wf.mkdir(parents=True)
    (wf / "stale.yml").write_text("# Generated by actionshelf from o/c (entry: stale).\nname: stale\n", encoding="utf-8")
    (wf / "ci.yml").write_text("# SPDX-" "License-Identifier: MIT\nname: ci\n", encoding="utf-8")  # split for reuse lint
    log = tmp_path / "argv"
    fake = tmp_path / "addlicense"
    fake.write_text(f'#!/usr/bin/env bash\nprintf "%s\\n" "$@" > "{log}"\n', encoding="utf-8")
    fake.chmod(0o755)
    status, _, out = execute(f'cd "{work}"\n' + script, {"RUNNER_TEMP": str(tmp_path), "ARGS": "--check ."}, tmp_path)
    assert status == 0, out
    assert log.read_text().splitlines() == ["--ignore", ".github/workflows/stale.yml", "--check", "."]


# --- deployments-prune ----------------------------------------------------------------------

PRUNE_FAKE_GH = r"""#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
with open(os.environ["GH_LOG"], "a", encoding="utf-8") as log:
    log.write("\0".join(args) + "\0\n")
data = json.loads(open(os.environ["GH_DATA"], encoding="utf-8").read())
method = args[args.index("-X") + 1] if "-X" in args else "GET"
url = next(a for a in args[1:] if a.startswith("repos/"))
path = url.split("?")[0]
if method != "GET":
    sys.exit(0)
if path.endswith("/environments"):
    if data.get("envs") is None:
        sys.exit(1)
    print("\n".join(data["envs"]))
elif path.endswith("/statuses"):
    print(data["states"].get(path.split("/")[-2], "none"))
else:  # the deployments list, as the --jq expression renders it
    print("\n".join("\t".join(d) for d in data["deployments"]))
"""


def prune(tmp, data, keep="1", dry="false"):
    script = run_block("deployments-prune.yml", "prune", "prune")
    bindir = tmp / "bin"
    bindir.mkdir(exist_ok=True)
    (bindir / "gh").write_text(PRUNE_FAKE_GH, encoding="utf-8")
    (bindir / "gh").chmod(0o755)
    (tmp / "data.json").write_text(json.dumps(data), encoding="utf-8")
    log, summary = tmp / "gh.log", tmp / "summary.md"
    env = {
        "PATH": f"{bindir}:{os.environ['PATH']}", "GH_LOG": str(log), "GH_DATA": str(tmp / "data.json"),
        "GH_TOKEN": "t", "REPO": "o/r", "KEEP": keep, "DRY_RUN": dry,
        "RUNNER_TEMP": str(tmp), "GITHUB_STEP_SUMMARY": str(summary),
    }
    done = subprocess.run([BASH, "-e", "-c", script], env=env, capture_output=True, text=True, check=False)  # noqa: S603
    calls = [line.split("\0")[:-1] for line in log.read_text().splitlines()] if log.exists() else []
    writes = [(c[c.index("-X") + 1], c[c.index("-X") + 2]) for c in calls if "-X" in c]
    return done.returncode, writes, done.stdout + done.stderr, summary.read_text() if summary.exists() else ""


DEPLOYMENTS = {
    "deployments": [  # unsorted on purpose: the script sorts by environment, then newest first
        ["github-pages", "2026-12-01T00:00:00Z", "11"],
        ["github-pages", "2026-12-03T00:00:00Z", "13"],
        ["github-pages", "2026-12-02T00:00:00Z", "12"],
        ["pypi", "2026-11-01T00:00:00Z", "21"],
    ],
    "states": {"13": "failure", "12": "success", "11": "inactive", "21": "success"},
    "envs": ["github-pages", "pypi", "old-preview"],
}


def test_prune_keeps_the_newest_and_the_live_one(tmp_path):
    status, writes, out, summary = prune(tmp_path, DEPLOYMENTS)
    assert status == 0, out
    # 13 is the newest (kept), 12 the live one (kept), 11 is already inactive: deleted without a status.
    assert writes == [("DELETE", "repos/o/r/deployments/11")]
    assert "| `github-pages` | 3 | 2 | 1 |" in summary
    assert "| `pypi` | 1 | 1 | 0 |" in summary
    assert "- `old-preview`" in summary


def test_prune_marks_a_deployment_inactive_before_deleting_it(tmp_path):
    data = {**DEPLOYMENTS, "states": {**DEPLOYMENTS["states"], "11": "success", "12": "error"}}
    status, writes, out, _ = prune(tmp_path, data)
    assert status == 0, out
    # 13 newest, 12 not live any more (11 is the newest success, so 11 is live): 12 goes.
    assert writes == [
        ("POST", "repos/o/r/deployments/12/statuses"),
        ("DELETE", "repos/o/r/deployments/12"),
    ]


def test_prune_dry_run_changes_nothing(tmp_path):
    status, writes, out, summary = prune(tmp_path, DEPLOYMENTS, dry="true")
    assert status == 0, out
    assert writes == []
    assert "dry run" in summary and "| `github-pages` | 3 | 2 | 1 |" in summary


@pytest.mark.parametrize("keep", ["0", "-1", "two", "1; rm -rf /"])
def test_prune_refuses_a_bad_keep(tmp_path, keep):
    status, writes, out, _ = prune(tmp_path, DEPLOYMENTS, keep=keep)
    assert status != 0 and "keep must be" in out
    assert writes == []


def test_prune_says_when_environments_cannot_be_listed(tmp_path):
    status, _, out, summary = prune(tmp_path, {**DEPLOYMENTS, "envs": None})
    assert status == 0, out
    assert "Environments not checked" in summary


JQ = shutil.which("jq")


@pytest.mark.skipif(JQ is None, reason="needs jq, as on runners")
def test_prune_jq_expressions_read_the_real_api_shapes():
    text = (ROOT / ".github" / "workflows" / "deployments-prune.yml").read_text(encoding="utf-8")
    list_jq = text.split("--jq '", 1)[1].split("'", 1)[0]
    state_jq = text.split("--jq '", 2)[2].split("'", 1)[0]
    page = [{"id": 7, "environment": "pypi", "created_at": "2026-12-01T00:00:00Z", "sha": "x"}]
    out = subprocess.run([JQ, "-r", list_jq], input=json.dumps(page), capture_output=True, text=True, check=True)  # noqa: S603
    assert out.stdout == "pypi\t2026-12-01T00:00:00Z\t7\n"
    statuses = [{"state": "success", "created_at": "2026-12-01T00:00:00Z"}, {"state": "inactive", "created_at": "2026-12-02T00:00:00Z"}]
    for given, want in ((statuses, "inactive"), ([], "none")):
        out = subprocess.run([JQ, "-r", state_jq], input=json.dumps(given), capture_output=True, text=True, check=True)  # noqa: S603
        assert out.stdout.strip() == want