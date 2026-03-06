"""Audit: check which features across all ac_presets lack concrete values."""
import json, os

d = 'preset_data/ac_presets'
total_feats = 0
empty_feats = 0
per_file = []

for fn in sorted(os.listdir(d)):
    if not fn.endswith('.json'):
        continue
    with open(os.path.join(d, fn), encoding='utf-8') as f:
        data = json.load(f)
    feats = data.get('features', {})
    if not feats:
        continue
    missing = []
    for k, v in feats.items():
        total_feats += 1
        keys = set(v.keys())
        # A feature has values if it has keys beyond label_vi and type
        has_val = bool(keys - {'label_vi', 'type'})
        if not has_val:
            empty_feats += 1
            missing.append(k)
    if missing:
        per_file.append((fn, len(feats), missing))

print(f"Total features across all files: {total_feats}")
print(f"Features WITHOUT values: {empty_feats}  ({100*empty_feats/total_feats:.1f}%)")
print(f"Features WITH values:    {total_feats - empty_feats}")
print(f"\nFiles with missing-value features ({len(per_file)}):")
for fn, total, missing in per_file:
    print(f"  {fn}: {len(missing)}/{total} missing → {missing}")
