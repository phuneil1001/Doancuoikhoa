"""
COOLIX Protocol Analysis & Full Preset Data Generator
Based on ir_Coolix.h / ir_Coolix.cpp from IRremoteESP8266 library.

Generates complete preset data for Coolix-compatible AC remotes
(Casper, Midea, Beko, Toshiba, Bosch, Fisher, etc.)
"""

import json

# ============================================================
# COOLIX PROTOCOL BIT LAYOUT (24-bit, CoolixProtocol union)
# ============================================================
# Bit[0]:     Unknown (always 0)
# Bit[1]:     ZoneFollow1
# Bit[2:3]:   Mode (2 bits)
# Bit[4:7]:   Temp (4 bits, Gray-code-like mapping)
# Bit[8:12]:  SensorTemp (5 bits)
# Bit[13:15]: Fan (3 bits)
# Bit[16:18]: Unknown (always 0)
# Bit[19]:    ZoneFollow2
# Bit[20:23]: Fixed header = 0xB (1011)

# Mode values (2 bits)
MODES = {
    "cool": 0b00,
    "dry":  0b01,
    "auto": 0b10,
    "heat": 0b11,
    # "fan" is synthetic: uses Dry mode (0b01) + special temp code 0xE
}

# Fan speed values (3 bits)
FANS = {
    "auto":        0b101,
    "auto0":       0b000,  # Only valid for Dry & Auto modes
    "min":         0b100,
    "med":         0b010,
    "max":         0b001,
    "zone_follow": 0b110,
    "fixed":       0b111,
}

# Temperature map (Celsius -> 4-bit code, Gray-code-like)
TEMP_MAP = {
    17: 0b0000,
    18: 0b0001,
    19: 0b0011,
    20: 0b0010,
    21: 0b0110,
    22: 0b0111,
    23: 0b0101,
    24: 0b0100,
    25: 0b1100,
    26: 0b1101,
    27: 0b1001,
    28: 0b1000,
    29: 0b1010,
    30: 0b1011,
}

FAN_TEMP_CODE = 0b1110          # Special temp code for Fan mode
SENSOR_TEMP_IGNORE = 0b11111    # 0x1F - sensor not used
FIXED_HEADER = 0xB              # Top 4 bits always 1011

# Fixed/Special state codes (toggle commands)
SPECIAL_CODES = {
    "power_off":    0xB27BE0,
    "swing":        0xB26BE0,
    "swing_h":      0xB5F5A2,
    "swing_v_step": 0xB20FE0,
    "sleep":        0xB2E003,
    "turbo":        0xB5F5A2,
    "led":          0xB5F5A5,
    "clean":        0xB5F5AA,
    "fan_cmd":      0xB2BFE4,
}

DEFAULT_STATE = 0xB21FC8  # On, 25C, Auto mode, Fan Auto0


def build_coolix(mode_val, fan_val, temp_code,
                 zone_follow=False, sensor_temp=SENSOR_TEMP_IGNORE):
    """Build 24-bit Coolix code from components."""
    raw = 0
    raw |= (0 & 0x1) << 0                           # bit 0: Unknown
    raw |= (1 if zone_follow else 0) << 1            # bit 1: ZoneFollow1
    raw |= (mode_val & 0x3) << 2                     # bit 2-3: Mode
    raw |= (temp_code & 0xF) << 4                    # bit 4-7: Temp
    raw |= (sensor_temp & 0x1F) << 8                 # bit 8-12: SensorTemp
    raw |= (fan_val & 0x7) << 13                     # bit 13-15: Fan
    raw |= (0b010 & 0x7) << 16                         # bit 16-18: Fixed 010 for normal states
    raw |= (1 if zone_follow else 0) << 19           # bit 19: ZoneFollow2
    raw |= (FIXED_HEADER & 0xF) << 20                # bit 20-23: Fixed 0xB
    return raw


def main():
    # Verify against known constants
    default = build_coolix(MODES["auto"], FANS["auto0"], TEMP_MAP[25])
    assert default == DEFAULT_STATE, \
        f"Default mismatch: got 0x{default:06X}, expected 0x{DEFAULT_STATE:06X}"
    print(f"[OK] Default state verified: 0x{default:06X}")

    # ========= BUILD COMPLETE PRESET DATA =========
    preset = {
        "protocol": "COOLIX",
        "nbits": 24,
        "freq_khz": 38,
        "repeat": 1,
        "brands": [
            "Casper", "Midea", "Beko", "Comfee", "Tokio",
            "Airwell", "Kastron", "Kaysun", "Toshiba", "Bosch", "Fisher"
        ],
        "special_commands": {},
        "commands": {},
    }

    # ---- Special (toggle) commands ----
    special_labels = {
        "power_off":    "Tắt nguồn",
        "swing":        "Đảo gió (toggle)",
        "swing_v_step": "Bước đảo dọc",
        "sleep":        "Chế độ ngủ (toggle)",
        "turbo":        "Turbo (toggle)",
        "led":          "Đèn LED (toggle)",
        "clean":        "Tự làm sạch (toggle)",
    }
    for key, label in special_labels.items():
        preset["special_commands"][key] = {
            "value": f"0x{SPECIAL_CODES[key]:06X}",
            "label_vi": label,
            "note": "toggle - gửi lần nữa để tắt"
        }

    # ---- COOL mode: 17-30°C x 4 fan speeds ----
    fan_labels = {"auto": "Tự động", "min": "Nhẹ", "med": "Vừa", "max": "Mạnh"}
    for temp_c in range(17, 31):
        for fan_name in ["auto", "min", "med", "max"]:
            code = build_coolix(MODES["cool"], FANS[fan_name], TEMP_MAP[temp_c])
            key = f"cool_{temp_c}c_fan_{fan_name}"
            preset["commands"][key] = {
                "value": f"0x{code:06X}",
                "label_vi": f"Làm lạnh {temp_c}°C Gió {fan_labels[fan_name]}",
                "mode": "cool",
                "temp": temp_c,
                "fan": fan_name,
            }

    # ---- HEAT mode: 17-30°C x 4 fan speeds ----
    for temp_c in range(17, 31):
        for fan_name in ["auto", "min", "med", "max"]:
            code = build_coolix(MODES["heat"], FANS[fan_name], TEMP_MAP[temp_c])
            key = f"heat_{temp_c}c_fan_{fan_name}"
            preset["commands"][key] = {
                "value": f"0x{code:06X}",
                "label_vi": f"Sưởi ấm {temp_c}°C Gió {fan_labels[fan_name]}",
                "mode": "heat",
                "temp": temp_c,
                "fan": fan_name,
            }

    # ---- AUTO mode: 17-30°C, fan Auto0 only ----
    for temp_c in range(17, 31):
        code = build_coolix(MODES["auto"], FANS["auto0"], TEMP_MAP[temp_c])
        key = f"auto_{temp_c}c"
        preset["commands"][key] = {
            "value": f"0x{code:06X}",
            "label_vi": f"Tự động {temp_c}°C",
            "mode": "auto",
            "temp": temp_c,
            "fan": "auto0",
        }

    # ---- DRY mode: 17-30°C, fan Auto0 only ----
    for temp_c in range(17, 31):
        code = build_coolix(MODES["dry"], FANS["auto0"], TEMP_MAP[temp_c])
        key = f"dry_{temp_c}c"
        preset["commands"][key] = {
            "value": f"0x{code:06X}",
            "label_vi": f"Hút ẩm {temp_c}°C",
            "mode": "dry",
            "temp": temp_c,
            "fan": "auto0",
        }

    # ---- FAN mode: 4 fan speeds, no temp control ----
    for fan_name in ["auto", "min", "med", "max"]:
        code = build_coolix(MODES["dry"], FANS[fan_name], FAN_TEMP_CODE)
        key = f"fan_fan_{fan_name}"
        preset["commands"][key] = {
            "value": f"0x{code:06X}",
            "label_vi": f"Quạt Gió {fan_labels[fan_name]}",
            "mode": "fan",
            "temp": None,
            "fan": fan_name,
        }

    # ---- Stats ----
    total_special = len(preset["special_commands"])
    total_normal = len(preset["commands"])
    print(f"\nGenerated {total_special} special + {total_normal} normal = "
          f"{total_special + total_normal} total commands")

    # ---- Print summary table ----
    print("\n" + "=" * 60)
    print("SPECIAL COMMANDS")
    print("=" * 60)
    for k, v in preset["special_commands"].items():
        print(f"  {k:20s} {v['value']}  {v['label_vi']}")

    print("\n" + "=" * 60)
    print("COOL mode (showing fan=auto only)")
    print("=" * 60)
    for t in range(17, 31):
        k = f"cool_{t}c_fan_auto"
        v = preset["commands"][k]
        print(f"  {t}°C => {v['value']}")

    print("\n" + "=" * 60)
    print("HEAT mode (showing fan=auto only)")
    print("=" * 60)
    for t in range(17, 31):
        k = f"heat_{t}c_fan_auto"
        v = preset["commands"][k]
        print(f"  {t}°C => {v['value']}")

    print("\n" + "=" * 60)
    print("AUTO mode")
    print("=" * 60)
    for t in range(17, 31):
        k = f"auto_{t}c"
        v = preset["commands"][k]
        print(f"  {t}°C => {v['value']}")

    print("\n" + "=" * 60)
    print("DRY mode")
    print("=" * 60)
    for t in range(17, 31):
        k = f"dry_{t}c"
        v = preset["commands"][k]
        print(f"  {t}°C => {v['value']}")

    print("\n" + "=" * 60)
    print("FAN mode")
    print("=" * 60)
    for fan_name in ["auto", "min", "med", "max"]:
        k = f"fan_fan_{fan_name}"
        v = preset["commands"][k]
        print(f"  Fan {fan_name:5s} => {v['value']}")

    # ---- Write JSON output ----
    output_path = "preset_data/coolix_full_preset.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(preset, f, ensure_ascii=False, indent=2)
    print(f"\n[SAVED] {output_path}")


if __name__ == "__main__":
    main()
