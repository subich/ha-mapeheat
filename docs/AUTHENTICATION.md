# Authentication

## How sign-in works

You sign in to your own Mapeheat account on Chemelex's login page at
`identity.mymapeheat.com`. Home Assistant never sees your password. The
integration uses Home Assistant's standard OAuth flow:

- authorization code with S256 PKCE (128-character verifier) and state checks
- scopes `openid openapi offline_access`
- redirect to `https://my.home-assistant.io/redirect/oauth`, which forwards the
  result to your own Home Assistant. If it asks, pick your instance's reachable
  URL.

No relay or hosted service of this project sits in between. Access and refresh
tokens are stored only in your Home Assistant config entry. Each config entry is
tied to the account subject in its token, so one Mapeheat account can only be
added once, and reauth refuses a different account.

Sign in from a desktop browser. On a phone, the link can open the installed
Mapeheat app and break the return to Home Assistant.

## OAuth clients

The integration offers two kinds of OAuth client:

- **Mapeheat community client.** Bundled in `community_oauth.py` and registered
  automatically, so most users enter no client ID or secret. It needs My Home
  Assistant: if you don't use `default_config:`, add `my:` to
  `configuration.yaml` and restart.
- **Your own registration.** Add it under Settings > Application Credentials >
  Mapeheat. It uses Home Assistant's normal callback. When more than one
  client exists, setup asks which one to use, and reauth keeps the one the
  entry already has.

### Where the community client comes from

The community client is the one shared by
[SmilesGalore's NuHeat Conductor](https://github.com/SmilesGalore/HA-Nuheat-Conductor)
([issue #3](https://github.com/SmilesGalore/HA-Nuheat-Conductor/issues/3)
explains its community use), taken from upstream commit
`f262c51d8e90b2998d2d30c17d74cd50d208d593`. The
[NuHeat community beta](https://github.com/kilo-WATT/nuheat-hacs-beta) ships it
too. Its maintainer reported that Chemelex approved sharing it, in a private
message that wasn't published.

That approval was reported for **NuHeat**. Sign-in to a Mapeheat account with
this client has been tested at `identity.mymapeheat.com` and works, but nobody
has reported approval from Mapei or Chemelex for using it with Mapeheat
accounts. If sign-in is ever rejected, use your own registration.

### Risks of a shared client

- The client secret is public, so it proves nothing about who is calling. On
  its own it gives no access to anyone's thermostat: each user still signs in,
  and the PKCE verifier must match.
- Every user depends on one vendor-controlled registration. If it is revoked,
  rotated, rate-limited or its callback changes, new sign-ins and token
  refreshes can fail for everyone using it.

## Errors

| Error | Meaning | What to do |
| --- | --- | --- |
| Authorization expired (HTTP 401 after one refresh) | The token is no longer valid. | Follow the reauthenticate prompt. |
| Permission denied (HTTP 403) | The OAuth application lacks access. The stored token is kept and no reauth starts. | Check the application's access. Relinking with the same application may not help. |
| Rate-limited | Mapeheat is throttling requests. | Wait for the cooldown. Don't relink. |
| `my_required` | The community client needs My Home Assistant. | Add `my:` and restart, or use your own registration. |

## Diagnostics

Settings > Devices & services > Mapeheat > the entry's menu > **Download
diagnostics** gives a snapshot from cached state. It doesn't sign in, refresh
or send commands. It holds only:

- integration and `chemelex-nuheat` versions, and the entry state
- device counts and whether the last update worked
- whether a rate-limit cooldown is active
- counts of commands still waiting for confirmation

It leaves out account and device identifiers, names, temperatures, schedules,
tokens, client credentials and raw API responses. Home Assistant adds its own
metadata to the download, so check the whole file and its name before posting
it publicly. Never post tokens, callback URLs or thermostat serial numbers.
