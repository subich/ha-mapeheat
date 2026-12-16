# Contributing

For install or sign-in help, start with the [README](README.md), then use the
[issue chooser](https://github.com/subich/nuheat-mapeheat/issues/new/choose).
Issues and attachments are public: leave out passwords, tokens, client secrets,
authorization headers, thermostat serial numbers, callback URLs, account names,
backups and `.storage` files.

## Before changing behavior

For a feature or a behavior fix, open an issue first and agree on the behavior
and its failure cases. The rules the code follows today are in
[docs/BEHAVIOR.md](docs/BEHAVIOR.md); update it in the same PR when behavior
changes. Typo and small doc fixes don't need an issue.

Keep these stable:

- the `mapeheat` domain
- config entry unique IDs (the OAuth account subject)
- entity and device unique IDs (thermostat serial numbers)
- the OAuth client an existing entry uses

Never make deleting and re-adding an entry the routine fix.

This repository no longer tracks
[kilo-WATT/nuheat-hacs-beta](https://github.com/kilo-WATT/nuheat-hacs-beta).
To bring over an upstream fix, port the tested behavior and its tests rather
than copying whole files, and link the upstream change in the PR.

## Checks

In a Python 3.14 virtual environment:

```sh
python -m pip install -r requirements-test.txt
python -m pytest -q
ruff check custom_components tests
ruff format --check custom_components tests
```

The suite uses synthetic accounts, tokens and thermostats. It needs no Mapeheat
account and no network. Keep it that way: use synthetic identifiers in tests and
examples.

Changes to controls need tests for the cases that apply: stale reads, failed or
uncertain writes, rapid commands, timeouts, unload, units and hold expiry. Keep
requested, accepted and confirmed state apart. Commands to a real thermostat or
account are out of scope for tests and need the owner's explicit OK.

For docs and templates, check structure, links and wording. A full test run
isn't needed for prose.

## Pull requests

Use a short descriptive branch, such as `fix/hold-expiry-rounding`. Titles follow
Conventional Commits (`type(scope): subject`), since they become the squash
commit. Fill in the [PR template](.github/PULL_REQUEST_TEMPLATE.md) with the
checks you actually ran. Don't tag or publish a release in an ordinary PR; see
[releases](README.md#releases).

Licensed under [Apache-2.0](LICENSE.md). Keep the attribution to upstream.
