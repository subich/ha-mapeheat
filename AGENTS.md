# Mapeheat development

A custom Home Assistant integration (`mapeheat` domain) for Mapeheat Thermo
Connect thermostats. It runs on the `chemelex-nuheat` library against
`identity.mymapeheat.com` and `api.mymapeheat.com`. It started as a fork of
kilo-WATT/nuheat-hacs-beta but no longer tracks it; port upstream fixes by hand.

- Read `docs/BEHAVIOR.md` before changing controls, confirmation or
  authentication, and update it when behavior changes.
- Keep the `mapeheat` domain, config entry unique IDs (the OAuth account
  subject) and entity/device unique IDs (thermostat serial numbers) stable.
- Use synthetic credentials, thermostat identifiers and examples. Keep private
  account data, serial numbers, tokens, callback URLs and hardware records out
  of Git.
- Tell requested, accepted and confirmed state apart. Don't describe a
  two-second read as guaranteed confirmation or an optimistic value as
  authoritative API state.
- Cover every affected control: stale reads, failed or uncertain writes, rapid
  commands, timeout, unload, units and explicit expiry where they apply.
- Don't send thermostat commands or use a real account unless the user asks.
- Release tags are semver (`v0.2.0`, betas `v0.2.0-beta.1`) matching `version`
  in `manifest.json`. No `-mapeheat` suffix.
- Checks, in a Python 3.14 venv: `python -m pytest -q`,
  `ruff check custom_components tests` and
  `ruff format --check custom_components tests`.
