# Thermostat controls

Each Mapeheat thermostat is one climate entity. This page covers what each
control does, the timed-hold action and how commands are confirmed.

## Modes and presets

| Control | What it does |
| --- | --- |
| Auto | Follow the thermostat's schedule. |
| Heat | Physical Manual mode at the selected target. |
| Off | Frost-protected Standby (5 °C / 41 °F). It doesn't cut power. |
| `run_schedule` preset | Follow the schedule and cancel any hold. |
| `temporary_hold` preset | Hold the target until the next scheduled event. |
| `permanent_hold` preset | Hold the target until you change or cancel it. |

Permanent hold isn't Heat. The thermostat reports it as a scheduled (Auto) state,
and physical Manual is never labelled as Permanent hold.

Use the preset values above in actions, state triggers and templates. Home
Assistant shows translated labels in the UI, but the stored state is the
snake_case value:

```yaml
action: climate.set_preset_mode
target:
  entity_id: climate.your_thermostat
data:
  preset_mode: permanent_hold
```

```yaml
trigger: state
entity_id: climate.your_thermostat
attribute: preset_mode
to: permanent_hold
```

## Target range

Targets go from **5 to 35 °C (41 to 95 °F)**, in your Home Assistant
temperature unit. A 5 °C target keeps the current mode and hold. Only Off
selects Standby. If the thermostat rejects a target, the integration reports it
and doesn't clip the value or send a different command instead.

Changing the target during a permanent or timed hold keeps the hold and its
expiry.

## Hold until a set time

The thermostat card's **Temporary hold** preset always ends at the next
scheduled event. The card has no end-time field, and an integration can't add
one: that would need a change to Home Assistant's frontend.

For a set end time, use the **Mapeheat: Set temporary hold** action. You don't
need to create anything: no helpers, dashboard edits or custom cards. In
Developer tools > Actions, pick the thermostat, a target and a future date and
time. In an automation or script:

```yaml
action: mapeheat.set_temporary_hold
target:
  entity_id: climate.your_thermostat
data:
  temperature: 21.5   # in your Home Assistant temperature unit
  hold_until: "{{ (now() + timedelta(hours=2)).isoformat() }}"
```

- Templates work in automations and scripts. In Developer tools, use the date
  picker or a literal ISO date and time.
- Local times use Home Assistant's timezone. During the repeated hour when
  daylight saving time ends, add an explicit offset such as `-05:00`.
- The expiry must be at least two seconds in the future; fractions of a second
  are dropped. Past, ambiguous or nonexistent local times and out-of-range
  targets fail before anything is sent.
- Selecting Run schedule, Heat, Off or another preset replaces the timed hold.

## How commands are confirmed

Commands are sent right away and never repeated automatically.

1. About two seconds after the last command, the integration reads the account
   again. Commands sent close together share one read.
2. Setpoints and Off show the requested value straight away. Other modes keep
   showing the cloud value until the read confirms them. Until then the entity
   is marked as assumed state.
3. Setpoint and mode reads retry every eight seconds for up to 30 seconds. A
   timed hold is confirmed only when both the target and the expiry match.
4. If nothing confirms within 30 seconds, the entity goes back to the cloud
   value and logs a warning. Check the Mapeheat app before you repeat the
   command, since the thermostat may have applied it anyway.

Normal polling runs every five minutes. You can turn on push-triggered updates
(experimental) in the integration's options; polling keeps running either way.

When Mapeheat rate-limits requests, commands fail with the wait time and aren't
queued. Reads wait for the cooldown.
