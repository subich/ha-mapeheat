# Mapeheat for Home Assistant

A custom Home Assistant integration for the Mapeheat Thermo Connect, Mapei's
rebranded NuHeat Signature floor-heating thermostat.

Mapeheat accounts sign in at `identity.mymapeheat.com` and use the API at
`api.mymapeheat.com`, so the NuHeat integration rejects them. This integration
uses its own `mapeheat` domain, so it can run next to NuHeat.

Unofficial. Install it as a HACS custom repository. Requires **Home Assistant
2026.10.2 or later**.

## Install

1. In HACS > Custom repositories, add `https://github.com/subich/ha-mapeheat`
   as **Integration**.
2. Download **Mapeheat** and restart Home Assistant.
3. In a **desktop browser**, open Settings > Devices & services > Add integration
   > **Mapeheat**. Sign in to your Mapeheat account and finish the return to
   Home Assistant.

The integration registers a shared community OAuth client on its own, so you
don't need to enter a client ID or secret. It's the client registered for the
NuHeat community beta, and sign-in to a Mapeheat account with it has been tested
and works. If it stops working, add your own registration under Settings >
Application Credentials > **Mapeheat** and pick it when asked. Community sign-in needs My Home Assistant: if you don't use
`default_config:`, add `my:` to `configuration.yaml` and restart.

Authorize from a desktop browser. On a phone, the login link can open the
installed Mapeheat app and break the return to Home Assistant. After setup, the
Home Assistant mobile app works as usual.

See [authentication](docs/AUTHENTICATION.md) for how sign-in works, where the
community client comes from and what sign-in errors mean.

### Moving from the earlier `nuheat`-domain version

Earlier releases of this repository ran under the `nuheat` domain. There's no
automatic migration:

1. Delete the old **NuHeat** entry under Settings > Devices & services.
2. Update this repository in HACS and restart. If `custom_components/nuheat`
   is still there, delete it and restart again. The repository was renamed from
   `subich/nuheat-mapeheat`; GitHub redirects the old URL, but if HACS can't find
   it, remove the custom repository and add `https://github.com/subich/ha-mapeheat`.
3. Add **Mapeheat** as above. Entities are recreated, usually with the same
   entity IDs. If one changed (for example it got a `_2` suffix), update the
   dashboards and automations that use it.

## Controls

Each thermostat is a climate entity with three presets: `run_schedule`,
`temporary_hold` (until the next scheduled event) and `permanent_hold`. It also
has Auto (schedule), Heat and Off (frost-protected Standby) modes.

For a hold with a set end time, use the **Mapeheat: Set temporary hold** action
in Developer tools > Actions, a script or an automation. Give a target in your
Home Assistant temperature unit and a future date and time. Local times use
Home Assistant's timezone. During the repeated hour at the end of daylight
saving time, use YAML with an explicit UTC offset. Changing the target later
keeps the expiry. Selecting Run schedule cancels the hold.

Commands go out right away. About two seconds after the last write, the
integration reads the account again, then retries every eight seconds for up to
30 seconds. Until the cloud confirms, the entity is marked as assumed state.
Setpoints and Off show the requested value; other modes keep showing the cloud
value. If confirmation doesn't arrive, it goes back to the cloud value and logs
a warning. Check the app before you repeat a command whose
outcome is uncertain. Writes are never repeated automatically.

Polling runs every five minutes. You can turn on push-triggered updates
(experimental) in the integration's options.

See [controls](docs/CONTROLS.md) for what each mode and preset does, the target
range, YAML examples for the hold action and how commands are confirmed.

## Releases

Releases are GitHub releases tagged with semver, such as `v0.2.0`, with no
suffix. Betas use a semver pre-release, such as `v0.2.0-beta.1`, and are marked
as pre-releases on GitHub. The tag matches `version` in `manifest.json`. Pick a
release in HACS rather than `main`; to see betas, turn on **Show beta versions**
for the repository in HACS.

`v0.2.0` is the first stable release of the separate `mapeheat` integration,
after `v0.2.0-beta.1`.
Earlier tags in this repository are not Mapeheat releases:

- `v0.1.0b3` to `v0.1.0b13` are upstream NuHeat beta releases.
- `v0.1.0b13-mapeheat.1` is the earlier build under the `nuheat` domain. To
  move off it, see [Moving from the earlier `nuheat`-domain
  version](#moving-from-the-earlier-nuheat-domain-version).

## Support

Report problems in [issues](https://github.com/subich/ha-mapeheat/issues/new/choose).
Remove credentials, tokens, serial numbers, callback URLs and account details
from anything you post.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full checklist.

```sh
python -m pip install -r requirements-test.txt   # inside a Python 3.14 venv
python -m pytest -q
ruff check custom_components tests
ruff format --check custom_components tests
```

## License and credits

Apache-2.0. See [LICENSE.md](LICENSE.md).

Derived from [kilo-WATT/nuheat-hacs-beta](https://github.com/kilo-WATT/nuheat-hacs-beta),
which derives from Home Assistant Core's NuHeat integration. API access uses the
[`chemelex-nuheat`](https://pypi.org/project/chemelex-nuheat/) library. Thanks
to [SmilesGalore](https://github.com/SmilesGalore/HA-Nuheat-Conductor) for the
community OAuth registration.
