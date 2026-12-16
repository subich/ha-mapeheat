# Behavior rules

The rules the integration's code and tests follow. Read this before changing
controls, confirmation or authentication, and keep it current when behavior
changes. User-facing explanations live in [controls](CONTROLS.md) and
[authentication](AUTHENTICATION.md).

Condensed from the upstream NuHeat beta's OpenSpec specifications
(`command-reconciliation`, `thermostat-controls`, `timed-holds` and
`authentication`), kept where they still describe this code. Timings and limits
marked *(library)* come from `chemelex-nuheat` 0.1.5.

## Terms

- **Requested:** what the user asked for.
- **Accepted:** the API returned success for the write.
- **Confirmed:** a later read shows the requested state.

Never treat an accepted write or an optimistic value as confirmed state.

## Modes and presets

- Presets are exactly `run_schedule`, `temporary_hold` and `permanent_hold`,
  advertised once each and reported as those snake_case values. Translations
  show "Run schedule", "Temporary hold" and "Permanent hold". Any other value,
  including the retired title-case spellings, fails validation before a write.
- Scheduled and held operation is Auto; physical Manual is Heat. Permanent hold
  is never reported as Heat, and Manual is never reported as Permanent hold.
- Off is frost-protected Standby (5 °C / 41 °F), not a power cut.
- `run_schedule` sends the schedule command; the target shown afterwards comes
  from readback. `temporary_hold` as a preset holds until the next scheduled
  event and never invents an expiry. `permanent_hold` holds an explicit target
  until superseded.

## Classifying state

- The v2 API reports Manual and Permanent hold the same way (mode 3). The
  library fills in the difference from optional v1 schedule details, matched
  by serial number, setpoint, mode and expiry.
- If those details are missing, forbidden or conflicting, the state stays
  unresolved. Don't guess Permanent hold or Standby. A target change that would
  need the distinction (and could silently turn a hold into Manual) is refused.
  Explicit mode choices still work.

## Temperatures

- Targets are 5–35 °C (41–95 °F) inclusive, for ordinary controls and the hold
  action alike. Out-of-range or non-finite targets fail before a write.
- A 5 °C target keeps the intended mode and any hold expiry. It never selects
  Off.
- User input is converted to Celsius exactly once per command. The API always
  receives Celsius.
- If the thermostat rejects an in-range target, report the failure. Don't clip
  the value, claim confirmation or send a substitute mode command.

## Timed holds

- `mapeheat.set_temporary_hold` takes a target in Home Assistant's unit and a
  future expiry. Offset-free times use Home Assistant's timezone.
- Past, nonexistent and ambiguous local times fail before a write. An explicit
  UTC offset resolves the repeated daylight-saving hour.
- Expiry is sent as whole-second UTC, and must be at least two seconds ahead
  *(library)*. There's no upper limit.
- Changing the target keeps an active expiry, including one still waiting for
  confirmation. Any other explicit control supersedes the pending hold.
- The card's Temporary hold preset keeps its next-schedule meaning. The docs
  must not claim it opens an expiry picker.

## Commands and confirmation

1. **Send immediately.** A command goes out when the user acts, not at the next
   poll. During a rate-limit cooldown it fails with the wait time and is not
   sent or queued, and no accepted target or mode is invented.
2. **Read back after every write.** Setpoints, all three presets, Heat, Auto,
   Off and On schedule a read about two seconds after the command completes.
   Commands close together reschedule that read, so there's one read and no
   duplicated writes.
3. **Bounded confirmation.** Setpoint and mode reads retry about every eight
   seconds for up to 30 seconds. A timed hold is confirmed only when target
   and expiry both match. When the window ends, pending state is dropped, the
   unconfirmed outcome is logged, and polling carries on. The 30 seconds run
   even while throttled.
4. **What's shown while pending.** An accepted setpoint is displayed straight
   away. Off is displayed optimistically until Standby confirms or the window
   ends. Other modes keep showing the cloud value. While anything is pending,
   the entity reports assumed state.
5. **Newest intent wins.** A read already in flight can't confirm a newer
   command. Reconciliation always targets the latest intent.
6. **Carry the accepted target.** A Temporary hold, Permanent hold or Heat sent
   right after a setpoint uses the accepted target, not stale cloud data,
   without resending the setpoint. With nothing pending, it uses the reported
   target.
7. **Never repeat a write.** After a failed or uncertain write (error, timeout,
   or success followed by a failed read), surface the error and schedule
   reads only.
8. **Later readback wins.** After Off, a poll that reports a schedule or hold
   updates the display; a stale Off assumption doesn't stick.

## Rate limits and deadlines

- HTTP 429 starts a cooldown shared by every request on the account client,
  required and optional. A valid `Retry-After` (seconds or HTTP date) sets its
  length; a missing or malformed header falls back to 60 seconds *(library)*.
  Nothing is sent until it ends.
- If an optional v1 read is throttled, usable v2 data is kept and the cooldown
  still applies.
- When the cooldown ends, reads resume, coalesced. Commands rejected during it
  are not sent automatically.
- Each HTTP request has a 15-second timeout, and each library operation 30
  seconds *(library)*. A whole control operation, including token waits and
  the post-write read, has 30 seconds. Token validation at setup has 30
  seconds.
- A timeout reports an uncertain outcome. It releases the per-entity lock,
  shows no optimistic success and never repeats the write.
- Unload or cancellation stops pending timers and work. No orphan callback
  starts network activity later.

## Authentication

- Every config entry is tied to its token's account subject. A fresh setup of
  an account that is already added aborts, and reauth with a different account
  aborts with `reauth_account_mismatch`.
- The community client is registered alongside stored Application Credentials
  and never replaces or deletes them. With several clients, setup asks which to
  use. Reauth keeps the entry's client while it's still registered.
- The community client needs My Home Assistant and aborts with `my_required`
  before redirecting if it's missing. Custom clients keep Home Assistant's
  normal callback and aren't forced onto the community one.
- OAuth uses S256 PKCE, refresh-token rotation and account ownership checks.
- HTTP 401 gets one forced token refresh and retry. If it persists, reauth
  starts.
- HTTP 403 means the application lacks permission, not that the login
  expired. Report it without clearing credentials, switching clients, forcing
  reauth, retrying the write, or turning a Permanent hold into Manual.
- When optional v1 details return 403, keep the v2 data and leave the state
  unresolved (see [Classifying state](#classifying-state)). A 401 on an
  optional read still counts as an authorization failure.
- Throttling, timeouts and permission errors keep entries, registry links,
  options and client choices. Messages name the failure without exposing
  tokens, callback URLs, thermostat identifiers or raw API responses.

## Privacy

Tests, examples and docs use synthetic credentials, accounts and serial numbers.
Diagnostics come from cached state only, and contain only versions, counts and
flags (see [authentication](AUTHENTICATION.md#diagnostics)).

## Not implemented yet

Upstream's `extend-nuheat-api-capabilities` proposal deferred two stages:

- **Energy reporting:** hourly estimated-Wh history per thermostat, newest
  first, in UTC buckets. Upstream planned typed models first, then optional
  disabled-by-default sensors.
- **Room-relative controls:** adjust relative to the measured room temperature
  (signed hundredths of a degree Celsius), not as setpoint increments.

Both rely on API behavior Chemelex described for NuHeat. Nobody has checked
it against `api.mymapeheat.com`. Details are in the
[upstream repository](https://github.com/kilo-WATT/nuheat-hacs-beta) under
`openspec/changes/extend-nuheat-api-capabilities/`.
