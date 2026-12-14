# Contributing

A workflow here runs in other people's repositories with their tokens, so every change meets the checklist below. For a new entry, open an issue first.

## A new or changed entry

Follow [write a catalog entry](https://gregoiref.github.io/actionshelf/how-to/write-a-catalog-entry/). In short:

- `permissions: {}` at the top and the minimum for each job, with a comment on any permission that is not obvious, and the entry in `catalog.yml` grants exactly that.
- `cache-mode: none`, `timeout-minutes`, an explicit runner and `persist-credentials: false`.
- Untrusted text, such as titles, bodies and branch names, only through `env:`.
- Actions pinned by exact tag, with the lockfile refreshed by `gh actions-lock`. Tools pinned by version with a `# pin:` comment, and downloads checked against a SHA-256. Nothing published less than 7 days ago.
- harden-runner as the first step of a job that holds a write or OIDC token, in block mode only with an `egress:` list measured on a runner.
- A test in `tests/test_run_blocks.py` for any logic in a `run:` block.
- A primary source, such as the official documentation, a schema or GitHub's code, cited next to any new syntax, input or version.

## Before you open a pull request

```sh
uvx actionshelf catalog-check .
uvx actionshelf doctor
gh actions-lock --verify
uv run --no-project --with ruamel.yaml==0.19.1 --with pytest==9.2.0 pytest tests   # in a Linux shell
```

CI also runs zizmor, actionlint and the current SchemaStore schema. The required check is `gate`.

## Commits and pull requests

Every commit carries a sign-off (`git commit -s`), which certifies the [Developer Certificate of Origin](https://developercertificate.org/).

The title is a gitmoji, then a Conventional Commits type, an optional scope and a short subject, for example `🔒 fix(heal): retry only trusted runs`.

A change that users see adds a fragment in `changelog.d/`, as its README explains.

The documentation and the comments are written in English, in full sentences, without bold lead-ins or em dashes.

A security problem goes through [SECURITY.md](SECURITY.md), never through a public issue.
