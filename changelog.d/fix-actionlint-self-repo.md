### Fixed

- The actionlint job of the `zizmor` entry accepts `$/` same-repository references, which actionshelf rule R3 asks for and actionlint 1.7.12 predates. It failed on every caller that followed the rule.
