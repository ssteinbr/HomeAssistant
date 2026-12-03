"""Snapshot the live Home Assistant setup into this repo (read-only against HA).

Usage (from the repo root, in a venv with `websockets` and `pyyaml`):
    python -I tools/export_live.py .
Reads HA_TOKEN from the hass-mcp env in ~/.claude.json. Left out: home/zone coordinates, account emails, person user IDs and tracker lists,
and the device/entity registries.
"""
import asyncio, json, os, re, sys, datetime, urllib.request
import websockets, yaml

OUT = sys.argv[1]
cfg = json.load(open(os.path.expanduser('~/.claude.json')))
env = None
def find(o):
    global env
    if isinstance(o, dict):
        if isinstance(o.get('hass-mcp'), dict) and 'env' in o['hass-mcp']:
            env = o['hass-mcp']['env']
        for v in o.values(): find(v)
find(cfg)
URL = 'http://192.168.0.227:8123'
TOK = env['HA_TOKEN']
TODAY = datetime.date.today().isoformat()
EMAIL = re.compile(r'[\w.%+-]+@[\w.-]+\.[a-z]{2,}', re.I)

class Str(str): pass
def str_rep(d, data):
    if '\n' in data:
        return d.represent_scalar('tag:yaml.org,2002:str', data, style='|')
    return d.represent_scalar('tag:yaml.org,2002:str', data)
yaml.add_representer(str, str_rep)

def dump(path, data, header):
    p = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w') as f:
        f.write(''.join(f'# {l}\n' for l in header.split('\n')))
        yaml.dump(data, f, sort_keys=False, allow_unicode=True, width=120)

def rest(path):
    r = urllib.request.Request(URL + path, headers={'Authorization': 'Bearer ' + TOK})
    return json.load(urllib.request.urlopen(r, timeout=30))

async def main():
    async with websockets.connect(URL.replace('http', 'ws') + '/api/websocket', max_size=None) as ws:
        await ws.recv()
        await ws.send(json.dumps({'type': 'auth', 'access_token': TOK}))
        assert json.loads(await ws.recv())['type'] == 'auth_ok'
        n = [0]
        async def call(t, **kw):
            n[0] += 1
            await ws.send(json.dumps({'id': n[0], 'type': t, **kw}))
            while True:
                m = json.loads(await ws.recv())
                if m.get('id') == n[0]:
                    if not m.get('success'):
                        return None
                    return m['result']

        core = await call('get_config')
        for k in ('latitude', 'longitude', 'elevation', 'allowlist_external_dirs', 'allowlist_external_urls', 'whitelist_external_dirs'):
            core.pop(k, None)
        core['components'] = sorted(core.get('components', []))
        dump('system/core.yaml', core, f'Live HA core config, exported {TODAY}. Home coordinates omitted.')

        areas = await call('config/area_registry/list') or []
        floors = await call('config/floor_registry/list') or []
        labels = await call('config/label_registry/list') or []
        devices = await call('config/device_registry/list') or []
        ents = await call('config/entity_registry/list') or []
        entries = await call('config_entries/get') or []
        area_name = {a['area_id']: a['name'] for a in areas}
        floor_name = {f['floor_id']: f['name'] for f in floors}
        entry_title = {e['entry_id']: f"{e['domain']}: {e['title']}" for e in entries}
        dev_name = {d['id']: d.get('name_by_user') or d.get('name') for d in devices}
        dev_area = {d['id']: d.get('area_id') for d in devices}

        dump('registry/areas.yaml', {
            'floors': [{'floor_id': f['floor_id'], 'name': f['name'], 'level': f.get('level')} for f in floors],
            'areas': [{'area_id': a['area_id'], 'name': a['name'], 'floor': floor_name.get(a.get('floor_id')),
                       'aliases': a.get('aliases') or None, 'labels': a.get('labels') or None} for a in areas],
            'labels': [{'label_id': l['label_id'], 'name': l['name']} for l in labels],
        }, f'Floors, areas and labels, exported {TODAY}.')

        dump('registry/integrations.yaml', [
            {'domain': e['domain'], 'title': EMAIL.sub('(account email)', e['title']), 'entry_id': e['entry_id'], 'state': e.get('state'),
             'source': e.get('source'), 'disabled_by': e.get('disabled_by')}
            for e in sorted(entries, key=lambda e: (e['domain'], e['title']))
        ], f'Config entries (integrations), exported {TODAY}. Credentials are never included.')

        # Device and entity registries are not saved: they inventory every household device.
        states = {s['entity_id']: s for s in rest('/api/states')}

        # automations / scripts / scenes
        autos = []
        for s in sorted(states.values(), key=lambda s: s['entity_id']):
            if s['entity_id'].startswith('automation.') and 'id' in s['attributes']:
                try:
                    c = rest(f"/api/config/automation/config/{s['attributes']['id']}")
                except Exception:
                    c = {'id': s['attributes']['id'], 'note': 'config not readable (YAML-defined?)'}
                c = {'entity_id': s['entity_id'], 'state': s['state'], **c}
                autos.append(c)
        dump('automations.yaml', autos, f'Automations ({len(autos)}), exported {TODAY}.\n"entity_id" and "state" (on/off) are added for reference; strip them before pasting into HA.')

        scripts = {}
        for s in states.values():
            if s['entity_id'].startswith('script.'):
                key = s['entity_id'].split('.', 1)[1]
                try:
                    scripts[key] = rest(f'/api/config/script/config/{key}')
                except Exception:
                    scripts[key] = {'note': 'config not readable'}
        dump('scripts.yaml', dict(sorted(scripts.items())), f'Scripts ({len(scripts)}), exported {TODAY}.')

        scenes = []
        for s in sorted(states.values(), key=lambda s: s['entity_id']):
            if s['entity_id'].startswith('scene.') and 'id' in s['attributes']:
                try:
                    scenes.append(rest(f"/api/config/scene/config/{s['attributes']['id']}"))
                except Exception:
                    scenes.append({'entity_id': s['entity_id'], 'note': 'not UI-managed (integration scene)'})
        dump('scenes.yaml', scenes, f'UI-managed scenes ({len(scenes)}), exported {TODAY}.')

        # helpers
        helpers = {}
        for dom in ('input_boolean', 'input_number', 'input_select', 'input_text', 'input_datetime', 'input_button',
                    'counter', 'timer', 'schedule', 'zone', 'person', 'tag'):
            r = await call(f'{dom}/list')
            if r:
                if dom == 'zone':
                    r = [{k: v for k, v in z.items() if k not in ('latitude', 'longitude')} for z in r]
                if dom == 'person':
                    r = {k: [{x: y for x, y in pp.items() if x not in ('user_id', 'device_trackers')} for pp in v] if isinstance(v, list) else v for k, v in r.items()}
                if dom == 'tag':
                    r = [{k: v for k, v in t.items() if k != 'id'} | {'id': '(omitted)'} for t in r]
                helpers[dom] = r
        dump('helpers.yaml', helpers, f'UI helpers, zones and persons, exported {TODAY}. Zone coordinates, person user IDs and tracker lists omitted.')

        # dashboards
        dashes = await call('lovelace/dashboards/list') or []
        # The built-in default Overview returns the same config as `lovelace`, so it isn't saved separately.
        index = [{k: d.get(k) for k in ('url_path', 'title', 'mode', 'icon', 'show_in_sidebar', 'require_admin')} for d in dashes]
        dump('dashboards/_index.yaml', index, f'Lovelace dashboards, exported {TODAY}.\nThe built-in default Overview returns the same config as `lovelace`, so it is not saved separately.')
        for d in index:
            c = await call('lovelace/config', url_path=d['url_path'], force=True)
            name = d['url_path'] or 'lovelace-default'
            if c is None:
                print('no config (auto-generated?):', name); continue
            p = os.path.join(OUT, 'dashboards', name + '.yaml')
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w') as f:
                f.write(f"# Home Assistant dashboard: {d['title']}  (url_path: {d['url_path'] or '(default)'})\n")
                f.write(f"# Live config exported {TODAY}.\n")
                f.write(f"# To re-apply: Settings > Dashboards > {d['title']} > ⋮ > Raw configuration editor, paste this file.\n")
                json.dump(c, f, indent=2, ensure_ascii=False); f.write('\n')
        print('ok', len(areas), 'areas', len(autos), 'automations', len(scripts), 'scripts', len(dashes), 'dashboards')

asyncio.run(main())
