# Home Assistant (config notes + dashboards)

Snapshot of the user's live Home Assistant setup (HA OS on a Raspberry Pi 4, 192.168.0.227, Tailscale
`homeassistant.tail8d3740.ts.net`): all dashboards, automations, scripts, helpers, areas, integrations and core config
(device/entity registries and personal details are deliberately not saved).
`main` mirrors the live setup as of the last `tools/export_live.py` run (first run 2026-12-03); the pre-sync repo is on
branch `archive/pre-live-sync-2026-12-03`. Owner: ssteinbr (private repo).

## Access

- The hass-mcp server (configured in `~/.claude.json`) is the normal way in. For what it can't do (automation configs,
  core config, repairs, entity/device registry), use REST/websocket with the token from hass-mcp's `env` — read it into
  a shell variable, never print it.
- Use `http://192.168.0.227:8123` or the Tailscale name (`homeassistant.local` resolves to IPv6 link-local first and breaks some clients).
- **Never send unauthenticated requests** (they count toward ip_ban). Never forward port 8123 or use DMZ.

## Rules

- **Only the `ha-*` dashboards may be rewritten** (only ha-all exists as of 2026-12-03; ha-overview, ha-lights and
  ha-sonos are no longer in HA). The user's own dashboards
  (light-switches, dashboard-sonos, apple-tv, map, lovelace, default Overview) are off-limits unless the user asks for
  a specific change to one (then make only that change, backing up the config first). Dry-run first.
  hass-mcp can't create dashboards; new ones are made in the HA UI first.
- After changing anything in HA, re-run `tools/export_live.py` (or save the changed piece, e.g. a dashboard into
  `dashboards/<url_path>.yaml`, keeping the comment header) so `main` keeps matching the live setup.
- Entity IDs are stale after renames — trust `friendly_name`. Two ecobees: `climate.my_ecobee_2` = **house** (ecobee3),
  `climate.my_ecobee` = **rental** (ecobee4) — not duplicates. `light.reading_lamp` = **TV Lamp** (Living room).
- Hue: the bridge is at 192.168.0.229 and its local API key is not stored. Auto mode blocks Claude from searching for it,
  so the user recovers it from old session `.jsonl` files with grep for `192.168.0.229/api/`. HA's Hue integration can't delete
  bulbs that are still paired, so "remove from HA" means disabling the device. Deleting a bulb or room on the bridge
  removes it from HA automatically. As of 2026-10-16, the unused bulbs and the Other and Andrea HQ rooms are disabled
  in HA but still paired.
- `person.ssteinbr` tracks every household device (user declined trimming it) — suspect it in presence bugs.
- Say plainly before any change the user hasn't asked for, and before anything that may trigger a macOS permission prompt.
- End commit messages with the Co-Authored-By line; commit/push only as part of an agreed change. Auto mode blocks
  pushing straight to `main`, so push a branch, open a PR with `gh`, and merge it.
- Tiffany Lamp = `switch.christmas_tree_lights_socket_1` (confirmed by a physical test 2026-10-27);
  `light.tiffany_lamp_socket_1` doesn't exist. The "Andrea's office" area was merged into Andrea HQ on 2026-10-27.
- Front Yard Christmas Lights = `switch.tp_link_smart_plug_c1c5_plug_2` (KP400 outlet 2, formerly "Bronze Lamp",
  renamed 2026-12-03). The old Tuya "Christmas Lights" plug (`switch.back_porch_lights`) was disabled in HA that day
  and removed from the Front Porch card (light-switches) and ha-all.

## To do

- **Remove the duplicate Tuya entry** (waiting on the user). Tuya is set up twice: "ssteinbr@gmail.com"
  (`9bbe7d761ede0b40baa77d2472476b9c`) owns all 13 Tuya entities, including `switch.christmas_tree_socket`
  ("Christmas Tree Socket", renamed from `christmas_village_socket` 2026-12-02), which the "Christmas Tree on
  at 7am" automation turns on.
  "1-2673940560" (`01K6GF8SRRR1VH1BTR74JMQ2XT`) owns no entities, only empty copies of the 7 plugs (the
  extra "Tiffany Lamp" device among them). Tuya can't remove single devices, so the fix is deleting that whole entry.
  Before doing it, the user wants to reset the Tuya password to confirm which cloud account each entry uses.

Related project: ~/MissionControl (monitoring collector that reads HA).
