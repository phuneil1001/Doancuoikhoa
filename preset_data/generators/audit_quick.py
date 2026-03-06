"""Quick audit: sample features from generated presets."""
import json, glob, os

files = sorted(glob.glob("preset_data/ac_presets/*_full_preset.json"))
print(f"Total files: {len(files)}")
print()

total_feat = 0
ok = 0
miss = 0

for f in files:
    data = json.load(open(f, encoding="utf-8"))
    proto = data["protocol"]
    for k, feat in data.get("features", {}).items():
        total_feat += 1
        ftype = feat.get("type", "?")
        has_val = any(feat.get(x) is not None for x in ("values", "value", "min", "max"))
        if has_val:
            ok += 1
        else:
            miss += 1
            print(f"  MISSING: {proto} -> {k} ({ftype})")

# Show samples
print("\n=== SAMPLE FEATURES ===")
for f in [files[0], files[15], files[30], files[45], files[-1]]:
    data = json.load(open(f, encoding="utf-8"))
    proto = data["protocol"]
    for k, feat in list(data.get("features", {}).items()):
        ftype = feat["type"]
        if ftype == "bool":
            print(f"  {proto:20s} {k:20s} bool     values={feat['values']}")
        elif ftype == "enum":
            print(f"  {proto:20s} {k:20s} enum     values={feat['values']}")
        elif ftype == "toggle_command":
            print(f"  {proto:20s} {k:20s} toggle   value={feat['value']}")
        elif ftype == "range":
            print(f"  {proto:20s} {k:20s} range    [{feat['min']}-{feat['max']}] {feat.get('unit','')}")

print(f"\n=== SUMMARY ===")
print(f"Total features: {total_feat}")
print(f"With values:    {ok}")
print(f"Missing values: {miss}")
if miss == 0:
    print("ALL FEATURES HAVE VALUES!")
