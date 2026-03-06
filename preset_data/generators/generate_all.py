#!/usr/bin/env python3
"""
Master runner – generates ALL AC preset JSON files.

Usage:  python preset_data/generators/generate_all.py
  (run from project root)

62 valid protocols → 62 JSON files in preset_data/ac_presets/
"""
import sys, os, time, glob, json

# ensure generators/ is on path
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PROJECT_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
os.chdir(PROJECT_ROOT)

# ── Import all generators ──────────────────────
from gen_gree import generate as gen_gree
from gen_samsung import generate as gen_samsung
from gen_daikin import generate as gen_daikin
from gen_fujitsu import generate as gen_fujitsu
from gen_electra import generate as gen_electra
from gen_neoclima import generate as gen_neoclima
from gen_kelvinator import generate as gen_kelvinator
from gen_coolix import generate as gen_coolix
from gen_lg import generate as gen_lg
from gen_midea import generate as gen_midea
from gen_value_based import generate as gen_value_based
from gen_simple_state import generate as gen_simple_state
from gen_haier import generate as gen_haier
from gen_hitachi import generate as gen_hitachi
from gen_mitsubishi import generate as gen_mitsubishi
from gen_mitsubishi_heavy import generate as gen_mheavy
from gen_panasonic import generate as gen_panasonic
from gen_sharp import generate as gen_sharp
from gen_tcl import generate as gen_tcl
from gen_remaining import generate as gen_remaining

GENERATORS = [
    ("Gree",              gen_gree),
    ("Samsung",           gen_samsung),
    ("Daikin (8 variants)", gen_daikin),
    ("Fujitsu",           gen_fujitsu),
    ("Electra",           gen_electra),
    ("Neoclima",          gen_neoclima),
    ("Kelvinator",        gen_kelvinator),
    ("Coolix",            gen_coolix),
    ("LG",                gen_lg),
    ("Midea",             gen_midea),
    ("Value-based (6)",   gen_value_based),
    ("Simple-state (5)",  gen_simple_state),
    ("Haier (4)",         gen_haier),
    ("Hitachi (6)",       gen_hitachi),
    ("Mitsubishi (3)",    gen_mitsubishi),
    ("MitsubishiHeavy (2)", gen_mheavy),
    ("Panasonic (2)",     gen_panasonic),
    ("Sharp",             gen_sharp),
    ("TCL + Teknopoint",  gen_tcl),
    ("Remaining (14)",    gen_remaining),
]

# 5 raw-only protocols to remove (no high-level class)
RAW_ONLY_FILES = [
    "carrier_ac128_full_preset.json",
    "daikin200_full_preset.json",
    "hitachi_ac3_full_preset.json",
    "sanyo_ac152_full_preset.json",
    "tcl96ac_full_preset.json",
]


def main():
    print("=" * 60)
    print("  AC Preset Generator – All Protocols")
    print("=" * 60)

    out_dir = os.path.join("preset_data", "ac_presets")
    os.makedirs(out_dir, exist_ok=True)

    t0 = time.time()
    total_files = 0
    total_commands = 0
    total_features = 0

    for name, gen_func in GENERATORS:
        print(f"\n▶ {name} ...", end=" ", flush=True)
        try:
            gen_func()
            print("OK")
        except Exception as e:
            print(f"ERROR: {e}")

    # Remove raw-only protocol files that shouldn't exist
    for fname in RAW_ONLY_FILES:
        p = os.path.join(out_dir, fname)
        if os.path.exists(p):
            os.remove(p)
            print(f"  🗑  Removed raw-only: {fname}")

    # ── Summary ────────────────────────────────
    files = sorted(glob.glob(os.path.join(out_dir, "*_full_preset.json")))
    features_missing = 0
    features_ok = 0
    for fp in files:
        with open(fp, "r", encoding="utf-8") as f:
            data = json.load(f)
        nc = len(data.get("commands", {}))
        nf = len(data.get("features", {}))
        total_commands += nc
        total_features += nf
        total_files += 1
        for k, feat in data.get("features", {}).items():
            has_val = any(feat.get(x) is not None
                         for x in ("values", "value", "min", "max"))
            if has_val:
                features_ok += 1
            else:
                features_missing += 1
                print(f"  ⚠ MISSING VALUES: {os.path.basename(fp)} → {k}")

    elapsed = time.time() - t0
    print(f"\n{'=' * 60}")
    print(f"  Generated {total_files} files, {total_commands:,} commands, {total_features} features")
    print(f"  Features OK: {features_ok} | Missing values: {features_missing}")
    if features_missing == 0:
        print(f"  ✅ ALL features have concrete values!")
    else:
        print(f"  ❌ {features_missing} features still missing values!")
    print(f"  Time: {elapsed:.1f}s")
    print("=" * 60)


if __name__ == "__main__":
    main()
