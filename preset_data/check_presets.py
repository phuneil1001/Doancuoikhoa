import json, os
d = 'preset_data/ac_presets'
files = [f for f in os.listdir(d) if f.endswith('.json')]
print(f'Total files: {len(files)}')
for fn in ['gree_full_preset.json', 'lg_full_preset.json', 'daikin2_full_preset.json', 'fujitsu_ac_full_preset.json', 'neoclima_full_preset.json']:
    with open(os.path.join(d, fn), encoding='utf-8') as f:
        data = json.load(f)
    sv = len(data.get('swing_v_positions', {}))
    sh = len(data.get('swing_h_positions', {}))
    sp = len(data.get('special_commands', {}))
    fe = len(data.get('features', {}))
    cm = len(data.get('commands', {}))
    print(f'\n{fn}: {sp} specials, {sv} swV, {sh} swH, {fe} features, {cm} cmds')
    if sp > 0:
        for k, v in data['special_commands'].items():
            print(f'  special: {k} = {v["label_vi"]}')
    if sv > 0:
        print(f'  swV positions: {list(data["swing_v_positions"].keys())}')
    if sh > 0:
        print(f'  swH positions: {list(data["swing_h_positions"].keys())}')
    if fe > 0:
        print(f'  features: {list(data["features"].keys())}')
