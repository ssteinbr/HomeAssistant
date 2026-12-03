# HomeAssistant

A snapshot of the live Home Assistant setup (HA OS on a Raspberry Pi 4), plus project notes in `CLAUDE.md`.

| Path | What |
|---|---|
| `dashboards/` | Every Lovelace dashboard's raw config (`_index.yaml` lists them) |
| `automations.yaml`, `scripts.yaml`, `scenes.yaml`, `helpers.yaml` | UI-managed automations, scripts, scenes, helpers/persons |
| `registry/` | Areas/floors/labels and integrations |
| `system/core.yaml` | Core config and loaded components (coordinates omitted) |
| `tools/export_live.py` | Re-runs the snapshot. Leaves out coordinates, account emails, person user IDs/trackers and the device/entity registries |

Pre-2026-12-03 copies (including the retired `ha-overview`, `ha-lights`, `ha-sonos` dashboards) are on the
`archive/pre-live-sync-2026-12-03` branch.
