# actionshelf-catalog

[![ci](https://github.com/GregoireF/actionshelf-catalog/actions/workflows/ci.yml/badge.svg)](https://github.com/GregoireF/actionshelf-catalog/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/GregoireF/actionshelf-catalog?sort=semver)](https://github.com/GregoireF/actionshelf-catalog/releases)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

This repository holds reusable GitHub Actions workflows, and the index that tells [actionshelf](https://github.com/GregoireF/actionshelf) how to call them. A repository lists the entries it wants in `.github/actionshelf.yml`. `actionshelf sync` then writes small callers that point here by commit SHA, and Dependabot moves them forward.

## Quick start

List the entries in your repository's manifest, then run `actionshelf sync`:

```yaml
# .github/actionshelf.yml in your repository
version: 1
catalog: GregoireF/actionshelf-catalog@v0.1.0
workflows: [zizmor, actions-lock, secrets, pr-title, dco, changelog, stale]
```

## Entries

| Entry | What it does | Layout |
|---|---|---|
| `zizmor` | Audits the workflows with zizmor and checks their syntax with actionlint. | grouped |
| `actions-lock` | Checks that the lockfile matches the workflows, with `gh actions-lock --verify`. | grouped |
| `codeql` | Runs CodeQL with the security-extended queries on the detected languages and the workflows. | grouped |
| `dependency-review` | Fails a pull request that adds a vulnerable dependency. | grouped |
| `secrets` | Scans the commits of a pull request or push with the gitleaks binary, pinned by SHA-256. | grouped |
| `pr-title` | Checks the gitmoji and Conventional Commits title with ship-it's parser. | grouped |
| `branch-name` | Checks the branch name with `ship check branch`. | grouped |
| `dco` | Checks the DCO sign-off of every commit with ship-it. | grouped |
| `changelog` | Requires a `changelog.d/` fragment for `feat`, `fix`, `perf` and `security` changes. | grouped |
| `license-headers` | Checks the SPDX header of every source file with addlicense. | grouped |
| `reuse` | Checks that every file has a known copyright and license, in its header or in `REUSE.toml`, with `reuse lint`. Replaces `license-headers` in repositories that follow REUSE. | grouped |
| `container` | Runs hadolint, pinned by SHA-256, and builds the image without pushing it. | grouped |
| `pr-labels` | Sets type and size labels with `ship label`. | grouped |
| `dependabot-automerge` | Merges the Dependabot updates the manifest allows. | grouped |
| `authorship` | Checks the Authorship section of the pull request template. | grouped |
| `links` | Finds broken links in Markdown with lychee. | own file |
| `scorecard` | Sends OpenSSF Scorecard results to code scanning, without an OIDC token. | own file |
| `scorecard-publish` | Sends Scorecard results to code scanning and to the public API for the badge, with an OIDC token. | own file |
| `labels` | Syncs the repository labels from ship-it's taxonomy with `ship sync`. | own file |
| `stale` | Marks and closes idle issues, and locks old threads. | own file |
| `keepalive` | Turns back on the workflows GitHub disabled for inactivity. | own file |
| `heal` | Re-runs a failed workflow once, then opens an issue. | own file |
| `deployments-prune` | Keeps the newest and the live deployment of each environment, deletes the others. | own file |
| `release-provenance` | Attests SLSA provenance and an SPDX SBOM, verified against the signer workflow and the source commit. You call it from your release workflow. | brick |

A grouped entry runs as a job of one workflow, behind a `gate` job, so a ruleset only has to require `gate`.

## What every workflow here guarantees

- `permissions: {}` at the top, the minimum for each job, and the caller can never grant more than `catalog.yml` lists.
- `cache-mode: none`, so no workflow restores or saves a cache.
- `timeout-minutes` and an explicit runner on each job, `ubuntu-slim` for light jobs and `ubuntu-26.04` for the others.
- `persist-credentials: false` on every checkout.
- Untrusted text, such as titles, bodies and branch names, reaches scripts only through `env:`.
- Actions pinned by exact tag with their SHAs in `.github/workflows/actions.lock`, tools pinned by version, downloads checked against a SHA-256, and nothing published less than 7 days ago.
- harden-runner as the first step of every job that holds a write or OIDC token, in block mode where the endpoints are known and in audit mode until they are measured.

This repository's own CI runs zizmor, actionlint, `actionshelf catalog-check`, the current SchemaStore schema and tests of the real `run:` blocks in `tests/`. The [threat model](https://gregoiref.github.io/actionshelf/explanation/threat-model/) goes through the threats, defenses and proofs of each workflow.

## Use it without actionshelf

Each workflow is a plain reusable workflow. Call it by full commit SHA, with the version in a comment, so that Dependabot keeps both up to date:

```yaml
jobs:
  zizmor:
    permissions: {contents: read, actions: read}
    uses: GregoireF/actionshelf-catalog/.github/workflows/zizmor.yml@<full commit SHA> # v0.1.0
```

A tag would be shorter, but the workflow lockfile does not pin calls to reusable workflows, and only a SHA does.

## Documentation

The catalog is documented with actionshelf, at <https://gregoiref.github.io/actionshelf/>:

- The [catalog reference](https://gregoiref.github.io/actionshelf/reference/catalog-entries/) gives the triggers, permissions, inputs, runners and pinned tools of each entry.
- [Write a catalog entry](https://gregoiref.github.io/actionshelf/how-to/write-a-catalog-entry/) walks through a new entry.
- The [threat model](https://gregoiref.github.io/actionshelf/explanation/threat-model/) goes through the threats, defenses and proofs of each workflow.

## Security

Report a vulnerability privately, as [SECURITY.md](SECURITY.md#reporting-a-vulnerability) describes. [How releases are protected](SECURITY.md#how-releases-are-protected) lists what guards the workflows before they are tagged.

## Contributing

New entries follow [write a catalog entry](https://gregoiref.github.io/actionshelf/how-to/write-a-catalog-entry/), and [CONTRIBUTING.md](CONTRIBUTING.md) lists what a pull request needs.

## License

The code is under Apache-2.0 and the documentation under CC-BY-4.0; `REUSE.toml` gives the license of every file.
