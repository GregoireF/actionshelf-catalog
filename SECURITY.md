# Security policy

The workflows in this repository run in other people's repositories, with their tokens, so a flaw here reaches every repository that uses them.

## Reporting a vulnerability

Report it privately through GitHub's [private vulnerability reporting](https://github.com/GregoireF/actionshelf-catalog/security/advisories/new), not in a public issue.

- You get a first answer within 7 days.
- A confirmed vulnerability is fixed in the next release, announced in a GitHub security advisory once the fix ships, and credited to you unless you prefer otherwise.

Worth reporting are, for example, a template injection, a permission broader than the entry needs, a downloaded tool that is not checked against its SHA-256, or a way for a pull request from a fork to get a write token.

The security contact is the maintainer, [@GregoireF](https://github.com/GregoireF), through the private report above.

## Supported versions

Only the latest release receives fixes. Releases are immutable, so a published tag never moves. Repositories pin a release by commit SHA, and a fix reaches them as a Dependabot pull request.

## How releases are protected

Every action is pinned in `.github/workflows/actions.lock`, which is checked on every pull request. New versions of actions and tools are adopted only after a seven-day cooldown. The repository's own CI runs zizmor, actionlint, gitleaks and `actionshelf catalog-check`.
