# Changelog

Each pull request adds its entry as a fragment in `changelog.d/`, and the fragments are folded in here when a version is released.

## [Unreleased]

Entries wait in [changelog.d](changelog.d/) until the next release.

## [0.1.0] - 2026-12-14

First release: the reusable workflows that `actionshelf sync` installs, each pinned by commit and described in `catalog.yml`.

### Added

- 24 entries: zizmor, actions-lock, codeql, dependency-review, secrets, pr-title, branch-name, dco, changelog, authorship, license-headers, reuse, container, pr-labels, dependabot-automerge, links, scorecard, scorecard-publish, labels, stale, keepalive, deployments-prune, heal, and the release-provenance brick.
- `catalog.yml` describes the triggers, permissions, inputs and egress of every entry, for actionshelf to read.
- Every workflow sets `permissions: {}` at the top and `cache-mode: none`, gives each job an explicit runner and a timeout, checks out with `persist-credentials: false`, passes untrusted text through `env:` only, pins actions by exact tag in `actions.lock`, and checks downloaded tools (gitleaks, hadolint, addlicense) against a pinned SHA-256.
- Every job that holds a write or OIDC token starts with harden-runner, including the `codeql` and `scorecard` jobs, which run it in audit mode until their endpoints are measured.
- The catalog's own CI runs zizmor, actionlint, actions-lock, secrets, reuse, pr-title, dco, changelog, `actionshelf catalog-check`, the SchemaStore schema and tests of the real `run:` blocks, behind a gate.
- The actionlint job of the `zizmor` entry accepts the `$/` same-repository references that actionshelf rule R3 asks for.
- Releases are exact, immutable tags (`vX.Y.Z`, with no moving major tag), created by `release.yml`, which fails rather than publish a release GitHub has not signed.

[Unreleased]: https://github.com/GregoireF/actionshelf-catalog/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/GregoireF/actionshelf-catalog/releases/tag/v0.1.0
