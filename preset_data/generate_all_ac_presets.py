"""
Master AC Preset Generator - COMPREHENSIVE Edition
===================================================
Generates FULL-STATE JSON preset files for ALL AC protocols in IRremoteESP8266.
Each protocol is meticulously extracted from the actual C++ header/source files.

Output types:
1. Value-based: exact hex values computed from bit layout + checksum
2. State-based: full parameter presets with ALL features/states

Usage: python preset_data/generate_all_ac_presets.py
Output: preset_data/ac_presets/<protocol_name>_full_preset.json
"""

import json
import os
import traceback

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def reverse_bits(value, nbits):
    result = 0
    for _ in range(nbits):
        result = (result << 1) | (value & 1)
        value >>= 1
    return result

def invert_bits(data, nbits):
    return (~data) & ((1 << nbits) - 1)

def popcount(value):
    return bin(value).count('1')

# ============================================================
# VIETNAMESE LABELS
# ============================================================

MODE_VI = {
    "cool": "Làm lạnh", "heat": "Sưởi ấm", "dry": "Hút ẩm",
    "auto": "Tự động", "fan": "Quạt", "off": "Tắt",
    "auto_dehumidify": "Tự động hút ẩm",
    "dry_cool": "Hút ẩm lạnh", "dehumidify": "Hút ẩm",
    "quick_laundry": "Sấy nhanh", "condensation_control": "Chống đọng sương",
}
FAN_VI = {
    "auto": "Tự động", "auto0": "Tự động", "auto2": "Tự động 2",
    "min": "Nhẹ nhất", "lowest": "Nhẹ nhất", "low": "Nhẹ",
    "med": "Vừa", "medium": "Vừa", "high": "Mạnh",
    "max": "Mạnh nhất", "turbo": "Turbo", "quiet": "Yên tĩnh",
    "silent": "Im lặng", "econo": "Tiết kiệm", "powerful": "Powerful",
    "auto_cool": "Tự động lạnh", "auto_hot": "Tự động nóng",
}
SWING_V_VI = {
    "auto": "Tự động", "swing": "Quét", "off": "Tắt",
    "highest": "Cao nhất", "high": "Cao", "upper_middle": "Trên giữa",
    "middle": "Giữa", "lower_middle": "Dưới giữa", "low": "Thấp",
    "lowest": "Thấp nhất", "step": "Bước", "toggle": "Chuyển đổi",
    "up": "Lên", "down": "Xuống", "middle_up": "Giữa lên",
    "middle_down": "Giữa xuống", "down_auto": "Xuống tự động",
    "middle_auto": "Giữa tự động", "up_auto": "Lên tự động",
    "coanda": "Coanda", "breeze": "Gió nhẹ", "circulate": "Tuần hoàn",
    "top": "Trên cùng", "bottom": "Dưới cùng",
    "last_pos": "Vị trí cuối", "on": "Bật", "ignore": "Bỏ qua",
    "last": "Vị trí cuối", "mid": "Giữa", "change": "Thay đổi",
    "fast": "Nhanh", "slow": "Chậm",
    "low_auto": "Thấp tự động", "high_auto": "Cao tự động",
    "vert": "Dọc", "horiz": "Ngang", "both": "Cả hai",
}
SWING_H_VI = {
    "auto": "Tự động", "off": "Tắt", "middle": "Giữa",
    "left_max": "Trái tối đa", "left": "Trái", "right": "Phải",
    "right_max": "Phải tối đa", "wide": "Rộng",
    "left_right": "Trái-Phải", "right_left": "Phải-Trái",
    "3d": "3D", "full_left": "Trái hết", "full_right": "Phải hết",
}
FEATURE_VI = {
    "power": "Nguồn", "power_off": "Tắt nguồn", "power_on": "Bật nguồn",
    "power_toggle": "Nguồn (toggle)",
    "swing_v": "Đảo gió dọc", "swing_h": "Đảo gió ngang",
    "swing": "Đảo gió",
    "swing_v_toggle": "Đảo gió dọc (toggle)", "swing_h_toggle": "Đảo gió ngang (toggle)",
    "turbo": "Turbo", "turbo_on": "Bật Turbo", "turbo_off": "Tắt Turbo",
    "econo": "Tiết kiệm", "econo_on": "Bật tiết kiệm", "econo_off": "Tắt tiết kiệm",
    "light": "Đèn LED", "light_on": "Bật đèn", "light_off": "Tắt đèn",
    "sleep": "Chế độ ngủ", "sleep_on": "Bật ngủ", "sleep_off": "Tắt ngủ",
    "clean": "Tự làm sạch", "clean_on": "Bật làm sạch", "clean_off": "Tắt làm sạch",
    "ion": "Ion", "ion_on": "Bật Ion", "ion_off": "Tắt Ion",
    "quiet": "Yên tĩnh", "quiet_on": "Bật yên tĩnh", "quiet_off": "Tắt yên tĩnh",
    "powerful": "Powerful", "powerful_on": "Bật Powerful", "powerful_off": "Tắt Powerful",
    "health": "Sức khỏe", "filter": "Lọc khí",
    "mold": "Chống nấm mốc", "comfort": "Thoải mái",
    "sensor": "Cảm biến", "ifeel": "iFeel",
    "xfan": "XFan", "display": "Màn hình",
    "fresh": "Không khí tươi", "hold": "Giữ",
    "follow": "Theo dõi", "8cheat": "Sưởi 8°C",
    "wifi": "WiFi", "beep": "Tiếng bíp",
    "eye": "Eye", "eye_auto": "Eye tự động",
    "natural_flow": "Gió tự nhiên",
    "boost": "Boost/Turbo", "super": "Super (Turbo)",
    "breeze": "Gió nhẹ", "windfree": "WindFree",
    "night": "Ban đêm", "save": "Tiết kiệm",
    "humid": "Độ ẩm", "purify": "Lọc không khí",
    "outside_quiet": "Dàn ngoài yên tĩnh",
    "10cheat": "Sưởi 10°C", "aux_heating": "Sưởi phụ",
    "step_vert": "Bước gió dọc", "step_horiz": "Bước gió ngang",
    "display_temp": "Hiển thị nhiệt độ",
    "fahrenheit": "Fahrenheit",
    "fresh_air": "Khí tươi", "sleep_timer": "Hẹn giờ ngủ",
    "zone_follow": "Theo vùng", "sensor_temp": "Cảm biến nhiệt",
    "beep_disable": "Tắt tiếng bíp",
    "timer": "Hẹn giờ", "timer_on": "Hẹn bật",
    "timer_off": "Hẹn tắt",
    "lock": "Khóa", "weekly_timer": "Hẹn giờ tuần",
    "power_button": "Nút nguồn",
    "6th_sense": "6th Sense",
    "max": "Tối đa", "ceiling": "Trần nhà", "wall": "Tường",
    "3d": "3D", "silent": "Im lặng",
    "half_degree": "0.5 độ",
    "absense_detect": "Phát hiện vắng mặt",
    "isee": "iSee",
    "swing_toggle": "Đảo gió (toggle)",
}


# ============================================================
# BRAND DATA (from each ir_*.h header comments)
# ============================================================

BRANDS = {
    "COOLIX": ["Casper", "Midea", "Beko", "Comfee", "Tokio", "Airwell",
               "Kastron", "Kaysun", "Toshiba", "Bosch", "Fisher"],
    "LG": ["LG", "General Electric"],
    "LG2": ["LG"],
    "MIDEA": ["Pioneer System", "Comfee", "Kaysun", "Keystone",
              "MrCool", "Midea", "Danby", "Trotec", "Lennox"],
    "TECO": ["Alaska"],
    "TRANSCOLD": ["Transcold"],
    "VESTEL_AC": ["Vestel"],
    "GOODWEATHER": ["Goodweather"],
    "DELONGHI_AC": ["Delonghi"],
    "CARRIER_AC64": ["Carrier", "Surrey"],
    "GREE": ["Gree", "EKOKAI", "RusClimate", "Green", "Amana",
             "Cooper & Hunter", "Vailland", "Soleus Air"],
    "SAMSUNG_AC": ["Samsung"],
    "DAIKIN": ["Daikin"], "DAIKIN2": ["Daikin"], "DAIKIN64": ["Daikin"],
    "DAIKIN128": ["Daikin"], "DAIKIN152": ["Daikin"], "DAIKIN160": ["Daikin"],
    "DAIKIN176": ["Daikin"], "DAIKIN200": ["Daikin"], "DAIKIN216": ["Daikin"],
    "PANASONIC_AC": ["Panasonic"], "PANASONIC_AC32": ["Panasonic"],
    "TOSHIBA_AC": ["Toshiba", "Carrier"],
    "MITSUBISHI_AC": ["Mitsubishi Electric"],
    "MITSUBISHI112": ["Mitsubishi Electric"],
    "MITSUBISHI136": ["Mitsubishi Electric"],
    "MITSUBISHI_HEAVY_88": ["Mitsubishi Heavy Industries"],
    "MITSUBISHI_HEAVY_152": ["Mitsubishi Heavy Industries"],
    "SHARP_AC": ["Sharp"],
    "FUJITSU_AC": ["Fujitsu", "Fujitsu General", "OGeneral"],
    "HITACHI_AC": ["Hitachi"], "HITACHI_AC1": ["Hitachi"],
    "HITACHI_AC3": ["Hitachi"], "HITACHI_AC264": ["Hitachi"],
    "HITACHI_AC296": ["Hitachi"], "HITACHI_AC344": ["Hitachi"],
    "HITACHI_AC424": ["Hitachi"],
    "ELECTRA_AC": ["AUX", "Electra", "Frigidaire", "Subtropic",
                   "Centek", "AEG", "Electrolux", "Delonghi"],
    "HAIER_AC": ["Haier"], "HAIER_AC_YRW02": ["Haier"],
    "HAIER_AC176": ["Haier", "Mabe", "Daichi"], "HAIER_AC160": ["Haier"],
    "WHIRLPOOL_AC": ["Whirlpool"],
    "NEOCLIMA": ["Neoclima", "Soleus Air"],
    "KELVINATOR": ["Kelvinator", "Gree", "Sharp"],
    "TCL112AC": ["Leberg", "TCL", "Daewoo", "Electrolux"],
    "TCL96AC": ["TCL"],
    "CORONA_AC": ["Corona"],
    "SANYO_AC": ["Sanyo"], "SANYO_AC152": ["Sanyo"],
    "ARGO": ["Argo"], "AMCOR": ["Amcor"],
    "BOSCH144": ["Bosch", "Durastar"],
    "RHOSS": ["Rhoss"], "MIRAGE": ["Mirage", "Maxell", "Tronitechnik"],
    "TRUMA": ["Truma"], "YORK": ["York"], "VOLTAS": ["Voltas"],
    "TROTEC": ["Trotec", "Duux"], "TROTEC_3550": ["Trotec"],
    "AIRTON": ["Airton"], "KELON168": ["Kelon", "Hisense"],
    "CARRIER_AC128": ["Carrier"], "TECHNIBEL_AC": ["Technibel"],
    "TEKNOPOINT": ["Teknopoint"],
}


# ============================================================
# COMMON BUILDER
# ============================================================

def make_preset(protocol, nbits, ptype, **extra):
    p = {
        "protocol": protocol,
        "type": ptype,
        "nbits": nbits,
        "freq_khz": 38,
        "repeat": 1,
        "brands": BRANDS.get(protocol, []),
        "special_commands": {},
        "swing_v_positions": {},
        "swing_h_positions": {},
        "features": {},
        "commands": {},
    }
    p.update(extra)
    return p

def add_special(preset, key, value_str, label=None, note=""):
    label = label or FEATURE_VI.get(key, key)
    preset["special_commands"][key] = {
        "value": value_str, "label_vi": label, "note": note
    }

def add_swing_v(preset, positions_dict):
    """positions_dict: {name: value (int or str)}"""
    for name, val in positions_dict.items():
        label = SWING_V_VI.get(name, name)
        if isinstance(val, int):
            if val > 0xFFFF:
                val_str = f"0x{val:07X}"
            elif val > 0xFF:
                val_str = f"0x{val:04X}"
            else:
                val_str = f"0x{val:02X}" if val > 0 else "0"
        else:
            val_str = str(val)
        preset["swing_v_positions"][name] = {
            "value": val_str, "label_vi": f"Gió dọc: {label}"
        }

def add_swing_h(preset, positions_dict):
    for name, val in positions_dict.items():
        label = SWING_H_VI.get(name, name)
        if isinstance(val, int):
            if val > 0xFFFF:
                val_str = f"0x{val:07X}"
            elif val > 0xFF:
                val_str = f"0x{val:04X}"
            else:
                val_str = f"0x{val:02X}" if val > 0 else "0"
        else:
            val_str = str(val)
        preset["swing_h_positions"][name] = {
            "value": val_str, "label_vi": f"Gió ngang: {label}"
        }

def add_features(preset, features_list):
    """Add boolean feature toggles."""
    for feat in features_list:
        label = FEATURE_VI.get(feat, feat)
        preset["features"][feat] = {"label_vi": label, "type": "toggle"}

def add_cmd(preset, mode, temp, fan, value_str=None, **extra):
    if temp is not None:
        key = f"{mode}_{temp}c_fan_{fan}"
        label = f"{MODE_VI.get(mode,mode)} {temp}°C Gió {FAN_VI.get(fan,fan)}"
    else:
        key = f"{mode}_fan_{fan}"
        label = f"{MODE_VI.get(mode,mode)} Gió {FAN_VI.get(fan,fan)}"
    entry = {"label_vi": label, "mode": mode, "temp": temp, "fan": fan}
    if value_str:
        entry["value"] = value_str
    entry.update(extra)
    preset["commands"][key] = entry

def gen_mode_combos(preset, modes, fans, temp_min, temp_max,
                    value_func=None, mode_values=None, fan_values=None):
    """Generate all mode/temp/fan combos. If value_func provided, compute hex."""
    main_fans = [f for f in fans if f not in ("turbo", "econo", "silent",
                 "powerful", "auto_cool", "auto_hot")]
    for mode in ["cool", "heat"]:
        if mode not in modes:
            continue
        for t in range(temp_min, temp_max + 1):
            for fn in main_fans:
                if value_func:
                    val = value_func(mode, t, fn)
                    add_cmd(preset, mode, t, fn, val)
                else:
                    add_cmd(preset, mode, t, fn,
                            mode_value=mode_values[mode],
                            fan_value=fan_values[fn])
    for mode in ["auto", "dry"]:
        if mode not in modes:
            continue
        auto_fan = "auto" if "auto" in fans else main_fans[0]
        for t in range(temp_min, temp_max + 1):
            if value_func:
                val = value_func(mode, t, auto_fan)
                add_cmd(preset, mode, t, auto_fan, val)
            else:
                add_cmd(preset, mode, t, auto_fan,
                        mode_value=mode_values[mode],
                        fan_value=fan_values[auto_fan])
    if "fan" in modes:
        dt = max(temp_min, min(24, temp_max))
        for fn in main_fans:
            if value_func:
                val = value_func("fan", dt, fn)
                add_cmd(preset, "fan", None, fn, val)
            else:
                add_cmd(preset, "fan", None, fn,
                        mode_value=mode_values["fan"],
                        fan_value=fan_values[fn])
    # Special modes (dehumidify, auto_dehumidify, etc.)
    for mode in modes:
        if mode in ("cool", "heat", "auto", "dry", "fan"):
            continue
        auto_fan = "auto" if "auto" in fans else main_fans[0]
        for t in range(temp_min, temp_max + 1):
            if value_func:
                val = value_func(mode, t, auto_fan)
                add_cmd(preset, mode, t, auto_fan, val)
            else:
                add_cmd(preset, mode, t, auto_fan,
                        mode_value=mode_values[mode],
                        fan_value=fan_values[auto_fan])


# ============================================================
# VALUE-BASED PROTOCOL GENERATORS
# ============================================================

# ==================== COOLIX (24-bit) ====================
def generate_coolix():
    """From ir_Coolix.h: 24-bit protocol used by Casper, Midea, Beko, etc."""
    TEMP_MAP = {
        17:0b0000, 18:0b0001, 19:0b0011, 20:0b0010,
        21:0b0110, 22:0b0111, 23:0b0101, 24:0b0100,
        25:0b1100, 26:0b1101, 27:0b1001, 28:0b1000,
        29:0b1010, 30:0b1011,
    }
    MODES = {"cool":0b00, "dry":0b01, "auto":0b10, "heat":0b11}
    FANS = {"auto":0b101, "min":0b100, "med":0b010, "max":0b001}
    FAN_A0 = 0b000

    def build(mode_v, fan_v, temp_code):
        raw = 0
        raw |= (mode_v & 0x3) << 2
        raw |= (temp_code & 0xF) << 4
        raw |= (0x1F) << 8           # SensorTemp ignore
        raw |= (fan_v & 0x7) << 13
        raw |= (0b010) << 16         # fixed bits
        raw |= (0xB) << 20           # header
        return raw

    p = make_preset("COOLIX", 24, "value")

    # --- 7 Special toggle commands (fixed codes) ---
    specials = {
        "power_off":    (0xB27BE0, "Tắt nguồn"),
        "swing":        (0xB26BE0, "Đảo gió (toggle)"),
        "swing_v_step": (0xB20FE0, "Bước đảo dọc"),
        "sleep":        (0xB2E003, "Chế độ ngủ (toggle)"),
        "turbo":        (0xB5F5A2, "Turbo (toggle)"),
        "led":          (0xB5F5A5, "Đèn LED (toggle)"),
        "clean":        (0xB5F5AA, "Tự làm sạch (toggle)"),
    }
    for k, (v, lbl) in specials.items():
        add_special(p, k, f"0x{v:06X}", lbl, "fixed toggle code")

    add_features(p, ["power", "swing_v_toggle", "sleep", "turbo", "light",
                     "clean", "zone_follow", "sensor_temp"])

    def val_func(mode, temp, fan):
        if mode == "fan":
            return f"0x{build(MODES['dry'], FANS[fan], 0b1110):06X}"
        m = MODES.get(mode, MODES["cool"])
        f = FANS.get(fan, FAN_A0) if mode in ("cool","heat") else FAN_A0
        return f"0x{build(m, f, TEMP_MAP[temp]):06X}"

    gen_mode_combos(p, {"cool","heat","auto","dry","fan"}, ["auto","min","med","max"],
                    17, 30, val_func)
    return p


# ==================== LG (28-bit) ====================
def generate_lg():
    """From ir_LG.h: 28-bit protocol. LGProtocol union: Sum(4) Fan(4) Temp(4)
       Mode(3) unused(3) Power(2) Sign(8=0x88)."""
    SIGN = 0x88
    MODES = {"cool":0, "dry":1, "fan":2, "auto":3, "heat":4}
    FANS = {"auto":5, "lowest":0, "low":1, "med":2, "high":4}

    def lg_cksum(s):
        """Sum of nibbles 1-6 (bits 4..27), lower 4 bits."""
        v = s >> 4
        r = 0
        for _ in range(6):
            r += v & 0xF
            v >>= 4
        return r & 0xF

    def build(mode, fan, temp_c):
        t = temp_c - 15
        raw = (fan & 0xF) << 4 | (t & 0xF) << 8 | (mode & 0x7) << 12 | (SIGN << 20)
        raw |= lg_cksum(raw)
        return raw

    p = make_preset("LG", 28, "value")

    # --- Special fixed codes (exact 28-bit values) ---
    add_special(p, "power_off",     "0x88C0051", "Tắt nguồn", "fixed code kLgAcOffCommand")
    add_special(p, "light_toggle",  "0x88C00A6", "Đèn LED (toggle)", "fixed code kLgAcLightToggle")
    add_special(p, "swing_v_toggle","0x8810001", "Đảo gió dọc (toggle)", "fixed code kLgAcSwingVToggle")

    # --- SwingV: 8 fixed 28-bit codes for each vane position ---
    add_swing_v(p, {
        "lowest":       0x8813048,
        "low":          0x8813059,
        "middle":       0x881306A,
        "upper_middle": 0x881307B,
        "high":         0x881308C,
        "highest":      0x881309D,
        "swing":        0x8813149,  # Auto swing
        "off":          0x881315A,
    })

    # --- SwingH: 2 fixed codes ---
    add_swing_h(p, {
        "auto": 0x881316B,
        "off":  0x881317C,
    })

    add_features(p, ["power", "light", "swing_v_toggle", "swing_v", "swing_h"])

    def val_func(mode, temp, fan):
        if mode == "fan":
            return f"0x{build(MODES['fan'], FANS[fan], 24):07X}"
        return f"0x{build(MODES[mode], FANS[fan], temp):07X}"

    gen_mode_combos(p, {"cool","heat","auto","dry","fan"},
                    ["auto","lowest","low","med","high"], 16, 30, val_func)
    return p


# ==================== MIDEA (48-bit) ====================
def generate_midea():
    """From ir_Midea.h: 48-bit protocol. Header=0b10100, Type=0b001 for commands.
       8 special toggle fixed codes."""
    MODES = {"cool":0, "dry":1, "auto":2, "heat":3, "fan":4}
    FANS = {"auto":0, "low":1, "med":2, "high":3}

    def midea_cksum(state_48):
        s = 0
        tmp = state_48
        for _ in range(5):
            tmp >>= 8
            s += reverse_bits(tmp & 0xFF, 8)
        s = (256 - s) & 0xFF
        return reverse_bits(s, 8)

    def build(mode, fan, temp_c, power=True):
        t = temp_c - 17
        raw = 0
        raw |= (0b10100) << 43  # header
        raw |= (0b001) << 40    # type=Command
        raw |= (1 if power else 0) << 38
        raw |= (fan & 0x3) << 34
        raw |= (mode & 0x7) << 32
        raw |= (t & 0x1F) << 24
        raw |= 1 << 16          # bit16=1
        raw |= 1 << 15          # disableSensor
        raw |= midea_cksum(raw)
        return raw

    p = make_preset("MIDEA", 48, "value")

    # --- ALL 8 special toggle fixed codes ---
    specials = {
        "toggle_swing_v":    (0xA201FFFFFF7C, "Đảo gió dọc (toggle)"),
        "toggle_econo":      (0xA202FFFFFF7E, "Tiết kiệm (toggle)"),
        "toggle_light":      (0xA208FFFFFF75, "Đèn LED (toggle)"),
        "toggle_turbo":      (0xA209FFFFFF74, "Turbo (toggle)"),
        "toggle_self_clean": (0xA20DFFFFFF70, "Tự làm sạch (toggle)"),
        "toggle_8cheat":     (0xA20FFFFFFF73, "Sưởi 8°C (toggle)"),
        "quiet_on":          (0xA212FFFFFF6E, "Yên tĩnh bật"),
        "quiet_off":         (0xA213FFFFFF6F, "Yên tĩnh tắt"),
    }
    for k, (v, lbl) in specials.items():
        add_special(p, k, f"0x{v:012X}", lbl, "fixed toggle code")

    add_features(p, ["power", "swing_v_toggle", "econo", "light", "turbo",
                     "clean", "8cheat", "quiet", "sleep", "sensor_temp",
                     "beep_disable", "fahrenheit"])

    def val_func(mode, temp, fan):
        if mode == "fan":
            return f"0x{build(MODES['fan'], FANS[fan], 24):012X}"
        return f"0x{build(MODES[mode], FANS[fan], temp):012X}"

    gen_mode_combos(p, {"cool","heat","auto","dry","fan"},
                    ["auto","low","med","high"], 17, 30, val_func)
    return p


# ==================== TECO (35-bit) ====================
def generate_teco():
    """From ir_Teco.h: 35-bit protocol. Alaska brand."""
    MODES = {"auto":0, "cool":1, "dry":2, "fan":3, "heat":4}
    FANS = {"auto":0, "low":1, "med":2, "high":3}

    def build(mode, fan, temp_c, power=True, swing=False, sleep=False,
              light=False, humid=False, save=False):
        t = temp_c - 16
        raw = (mode & 0x7)
        raw |= (1 if power else 0) << 3
        raw |= (fan & 0x3) << 4
        raw |= (1 if swing else 0) << 6
        raw |= (1 if sleep else 0) << 7
        raw |= (t & 0xF) << 8
        raw |= (1 if humid else 0) << 20
        raw |= (1 if light else 0) << 21
        raw |= (1 if save else 0) << 23
        raw |= 0x50 << 24
        raw |= (0x02 & 0x7) << 32
        return raw

    p = make_preset("TECO", 35, "value")

    add_features(p, ["power", "swing", "sleep", "light", "humid", "save", "timer"])

    # Special combos showing each feature flag ON at cool/25C/auto
    for extra_name, extra_kw in [
        ("swing_on", {"swing": True}),
        ("sleep_on", {"sleep": True}),
        ("light_on", {"light": True}),
        ("save_on",  {"save": True}),
        ("humid_on", {"humid": True}),
    ]:
        code = build(MODES["cool"], FANS["auto"], 25, **extra_kw)
        add_special(p, f"cool_25c_{extra_name}", f"0x{code:09X}",
                    f"Làm lạnh 25°C {extra_name.replace('_', ' ')}",
                    "example state with feature on")

    def val_func(mode, temp, fan):
        m = MODES.get(mode, 0)
        f = FANS.get(fan, 0)
        if mode == "fan":
            return f"0x{build(m, f, 24):09X}"
        return f"0x{build(m, f, temp):09X}"

    gen_mode_combos(p, {"cool","heat","auto","dry","fan"},
                    ["auto","low","med","high"], 16, 30, val_func)
    return p


# ==================== TRANSCOLD (24-bit) ====================
def generate_transcold():
    """From ir_Transcold.h: 24-bit protocol."""
    MODES = {"cool":0x6, "dry":0xC, "auto":0xE, "heat":0xA, "fan":0x2}
    FANS = {"min":0x9, "med":0xD, "max":0xB, "auto":0xF}

    def encode_temp(c):
        t = max(18, min(30, c)) - 18 + 1
        t = invert_bits(t, 4)
        t = reverse_bits(t, 4)
        return t

    def build(mode, fan, temp_code):
        raw = (temp_code & 0xF) << 8 | (mode & 0xF) << 12 | (fan & 0xF) << 16
        return raw

    p = make_preset("TRANSCOLD", 24, "value")

    add_special(p, "power_off", "0xE97954", "Tắt nguồn", "fixed code")
    add_special(p, "swing",     "0xE76054", "Đảo gió",   "fixed code")

    add_features(p, ["power", "swing"])

    def val_func(mode, temp, fan):
        m = MODES.get(mode, MODES["cool"])
        f = FANS.get(fan, FANS["auto"])
        if mode == "fan":
            return f"0x{build(MODES['fan'], f, 0xF):06X}"
        tc = encode_temp(temp)
        return f"0x{build(m, f, tc):06X}"

    gen_mode_combos(p, {"cool","heat","auto","dry","fan"},
                    ["auto","min","med","max"], 18, 30, val_func)
    return p


# ==================== VESTEL (56-bit) ====================
def generate_vestel():
    """From ir_Vestel.h: 56-bit protocol."""
    MODES = {"auto":0, "cool":1, "dry":2, "fan":3, "heat":4}
    FANS = {"auto":1, "low":5, "med":9, "high":0xB, "auto_cool":0xC, "auto_hot":0xD}

    def vestel_cksum(st):
        data = (st >> 20) & ((1 << 44) - 1)
        return 0xFF - (popcount(data) + 2)

    def build(mode, fan, temp_c, power=True, swing=0xF, turbo_sleep=1, ion=False):
        t = temp_c - 16
        raw = 0x201  # signature
        raw |= (swing & 0xF) << 20
        raw |= (turbo_sleep & 0xF) << 24
        raw |= (t & 0xF) << 36
        raw |= (fan & 0xF) << 40
        raw |= (mode & 0x7) << 44
        raw |= (1 if ion else 0) << 50
        raw |= ((0b11 if power else 0b00) & 0x3) << 52
        raw |= (vestel_cksum(raw) & 0xFF) << 12
        return raw

    p = make_preset("VESTEL_AC", 56, "value")

    # Special state examples
    for name, kw, feat_label in [
        ("turbo",    {"turbo_sleep":7},  "Turbo"),
        ("sleep",    {"turbo_sleep":3},  "Chế độ ngủ"),
        ("ion_on",   {"ion":True},       "Ion bật"),
        ("swing_on", {"swing":0xA},      "Đảo gió bật"),
    ]:
        code = build(MODES["cool"], FANS["auto"], 25, **kw)
        add_special(p, name, f"0x{code:014X}", feat_label, "example state")

    add_features(p, ["power", "swing", "turbo", "sleep", "ion", "timer"])

    def val_func(mode, temp, fan):
        m = MODES.get(mode, 0)
        f = FANS.get(fan, 1)
        if mode == "fan":
            return f"0x{build(m, f, 24):014X}"
        return f"0x{build(m, f, temp):014X}"

    gen_mode_combos(p, {"cool","heat","auto","dry","fan"},
                    ["auto","low","med","high"], 16, 30, val_func)
    return p


# ==================== GOODWEATHER (48-bit) ====================
def generate_goodweather():
    """From ir_Goodweather.h: 48-bit protocol."""
    MODES = {"auto":0, "cool":1, "dry":2, "fan":3, "heat":4}
    FANS = {"auto":0, "high":1, "med":2, "low":3}
    CMDS = {"power":0, "mode":1, "up_temp":2, "down_temp":3, "swing":4,
            "fan":5, "timer":6, "airflow":7, "hold":8, "sleep":9,
            "turbo":0xA, "light":0xB}

    def build(mode, fan, temp_c, power=True, cmd=0, swing=0b10,
              sleep=False, turbo=False, light=False, airflow=False):
        t = temp_c - 16
        raw = 0
        raw |= (1 if light else 0) << 8
        raw |= (1 if turbo else 0) << 11
        raw |= (cmd & 0xF) << 16
        raw |= (1 if sleep else 0) << 24
        raw |= (1 if power else 0) << 25
        raw |= (swing & 0x3) << 26
        raw |= (1 if airflow else 0) << 28
        raw |= (fan & 0x3) << 29
        raw |= (t & 0xF) << 32
        raw |= (mode & 0x7) << 37
        return raw

    p = make_preset("GOODWEATHER", 48, "value")

    # Command-type special commands
    for k, cmdval in CMDS.items():
        code = build(MODES["cool"], FANS["auto"], 25, cmd=cmdval)
        add_special(p, f"cmd_{k}", f"0x{code:012X}",
                    FEATURE_VI.get(k, k), f"command byte = 0x{cmdval:X}")

    add_swing_v(p, {"fast": 0, "slow": 1, "off": 2})

    add_features(p, ["power", "swing", "sleep", "turbo", "light",
                     "airflow", "hold"])

    def val_func(mode, temp, fan):
        m = MODES.get(mode, 0)
        f = FANS.get(fan, 0)
        if mode == "fan":
            return f"0x{build(m, f, 24):012X}"
        return f"0x{build(m, f, temp):012X}"

    gen_mode_combos(p, {"cool","heat","auto","dry","fan"},
                    ["auto","high","med","low"], 16, 31, val_func)
    return p


# ==================== DELONGHI (64-bit) ====================
def generate_delonghi():
    """From ir_Delonghi.h: 64-bit protocol."""
    MODES = {"cool":0b000, "dry":0b001, "fan":0b010, "auto":0b100}
    FANS = {"auto":0, "high":1, "med":2, "low":3}

    def d_cksum(st):
        s = 0
        t = st
        for _ in range(7):
            s += t & 0xFF
            t >>= 8
        return s & 0xFF

    def build(mode, fan, temp_c, power=True, boost=False, sleep=False):
        if mode in (0b100, 0b001):
            t = 0
        elif mode == 0b010:
            t = 6
        else:
            t = temp_c - 18 + 1
        raw = 0x53  # header byte
        raw |= (t & 0x1F) << 8
        raw |= (fan & 0x3) << 13
        raw |= (1 if power else 0) << 16
        raw |= (mode & 0x7) << 17
        raw |= (1 if boost else 0) << 20
        raw |= (1 if sleep else 0) << 21
        raw |= d_cksum(raw) << 56
        return raw

    p = make_preset("DELONGHI_AC", 64, "value")

    code_boost = build(MODES["cool"], FANS["auto"], 25, boost=True)
    add_special(p, "boost", f"0x{code_boost:016X}", "Boost/Turbo", "example")
    code_sleep = build(MODES["cool"], FANS["auto"], 25, sleep=True)
    add_special(p, "sleep", f"0x{code_sleep:016X}", "Chế độ ngủ", "example")

    add_features(p, ["power", "boost", "sleep", "timer_on", "timer_off", "fahrenheit"])

    def val_func(mode, temp, fan):
        m = MODES.get(mode, MODES["cool"])
        f = FANS.get(fan, 0)
        if mode == "fan":
            return f"0x{build(m, f, 24):016X}"
        return f"0x{build(m, f, temp):016X}"

    gen_mode_combos(p, {"cool","auto","dry","fan"},
                    ["auto","high","med","low"], 18, 32, val_func)
    return p


# ==================== CARRIER_AC64 (64-bit) ====================
def generate_carrier_ac64():
    """From ir_Carrier.h: 64-bit Carrier/Surrey protocol."""
    MODES = {"heat":1, "cool":2, "fan":3}
    FANS = {"auto":0, "low":1, "med":2, "high":3}

    def c_cksum(st):
        data = (st >> 20) & ((1 << 44) - 1)
        r = 0
        while data:
            r += data & 0xF
            data >>= 4
        return r & 0xF

    def build(mode, fan, temp_c, power=True, swing_v=False, sleep=False):
        t = temp_c - 16
        raw = 0
        raw |= (mode & 0x3) << 20
        raw |= (fan & 0x3) << 22
        raw |= (t & 0xF) << 24
        raw |= (1 if swing_v else 0) << 29
        raw |= (1 if power else 0) << 36
        raw |= (1 if sleep else 0) << 39
        raw |= (c_cksum(raw) & 0xF) << 16
        return raw

    p = make_preset("CARRIER_AC64", 64, "value")

    for name, kw in [("swing_v_on", {"swing_v":True}), ("sleep_on", {"sleep":True})]:
        code = build(MODES["cool"], FANS["auto"], 25, **kw)
        add_special(p, name, f"0x{code:016X}", FEATURE_VI.get(name, name), "example state")

    add_features(p, ["power", "swing_v", "sleep", "timer_on", "timer_off"])

    def val_func(mode, temp, fan):
        m = MODES.get(mode, MODES["cool"])
        f = FANS.get(fan, 0)
        if mode == "fan":
            return f"0x{build(MODES['fan'], f, 24):016X}"
        return f"0x{build(m, f, temp):016X}"

    gen_mode_combos(p, {"cool","heat","fan"},
                    ["auto","low","med","high"], 16, 30, val_func)
    return p


# ============================================================
# STATE-BASED PROTOCOL BUILDER
# ============================================================

def _state(proto, nbits, sl, modes, fans, tmin, tmax,
           swing_v=None, swing_h=None, specials=None, features=None, **extra):
    """Build a state-based protocol preset with FULL feature set."""
    p = make_preset(proto, nbits, "state", state_length=sl,
                    mode_values=modes, fan_values=fans,
                    temp_range={"min": tmin, "max": tmax})

    if swing_v:
        add_swing_v(p, swing_v)
    if swing_h:
        add_swing_h(p, swing_h)
    if specials:
        for k, (lbl, note) in specials.items():
            add_special(p, k, "", lbl, note)
    if features:
        add_features(p, features)

    p.update(extra)

    gen_mode_combos(p, set(modes.keys()), list(fans.keys()),
                    tmin, tmax,
                    mode_values=modes, fan_values=fans)
    return p


# ============================================================
# STATE-BASED PROTOCOL GENERATORS
# ============================================================

# ----- GREE (64-bit, 8 bytes) -----
# From ir_Gree.h: 10 swingV pos, 7 swingH pos, Econo mode=5, DisplayTemp
def gen_gree():
    return _state("GREE", 64, 8,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "min":1, "med":2, "max":3},
        tmin=16, tmax=30,
        swing_v={
            "last_pos":0, "auto":1, "up":2, "middle_up":3, "middle":4,
            "middle_down":5, "down":6, "down_auto":7, "middle_auto":9,
            "up_auto":11,
        },
        swing_h={
            "off":0, "auto":1, "left_max":2, "left":3, "middle":4,
            "right":5, "right_max":6,
        },
        specials={
            "econo_mode": ("Chế độ tiết kiệm (mode=5)", "kGreeEcono=5, set as mode"),
            "display_temp_off":     ("Tắt hiển thị nhiệt", "DisplayTemp=0"),
            "display_temp_set":     ("Hiển thị nhiệt đặt", "DisplayTemp=1"),
            "display_temp_inside":  ("Hiển thị nhiệt trong", "DisplayTemp=2"),
            "display_temp_outside": ("Hiển thị nhiệt ngoài", "DisplayTemp=3"),
        },
        features=["power", "sleep", "turbo", "light", "xfan", "ifeel",
                  "wifi", "econo", "swing_v", "swing_h", "display_temp",
                  "fahrenheit", "timer"],
    )

# ----- SAMSUNG_AC (112-bit, 14 bytes) -----
# From ir_Samsung.h: 4 special fan modes, AutoTemp=25
def gen_samsung():
    return _state("SAMSUNG_AC", 112, 14,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "low":2, "med":4, "high":5, "auto2":6, "turbo":7},
        tmin=16, tmax=30,
        specials={
            "fan_powerful": ("Powerful (fan special=0b0011)", "Samsung fan_special"),
            "fan_breeze":   ("Gió nhẹ Breeze (fan special=0b1001)", "Samsung fan_special"),
            "fan_windfree": ("WindFree (fan special=0b1010)", "Samsung fan_special"),
            "fan_econo":    ("Tiết kiệm (fan special=0b0101)", "Samsung fan_special"),
        },
        features=["power", "swing_v", "display", "clean", "ion", "beep",
                  "quiet", "sleep", "turbo", "powerful", "breeze", "windfree",
                  "econo"],
    )

# ----- DAIKIN (280-bit, 35 bytes) -----
def gen_daikin():
    return _state("DAIKIN", 280, 35,
        modes={"auto":0, "dry":2, "cool":3, "heat":4, "fan":6},
        fans={"auto":10, "min":1, "med":3, "max":5, "quiet":11},
        tmin=10, tmax=32,
        swing_v={"on":0xF, "off":0},
        specials={
            "light_bright": ("Đèn sáng", "light=1"),
            "light_dim":    ("Đèn mờ", "light=2"),
            "light_off":    ("Tắt đèn", "light=3"),
            "beep_loud":    ("Bíp to", "beep=2"),
            "beep_quiet":   ("Bíp nhỏ", "beep=1"),
            "beep_off":     ("Tắt bíp", "beep=3"),
        },
        features=["power", "swing_v", "powerful", "quiet", "econo", "mold",
                  "comfort", "sensor", "weekly_timer", "light", "beep"],
    )

# ----- DAIKIN2 (312-bit, 39 bytes) -----
# From ir_Daikin.h: 10 swingV, 8 swingH, humidity levels
def gen_daikin2():
    return _state("DAIKIN2", 312, 39,
        modes={"auto":0, "dry":2, "cool":3, "heat":4, "fan":6},
        fans={"auto":10, "min":1, "med":3, "max":5, "quiet":11},
        tmin=10, tmax=32,
        swing_v={
            "highest":1, "high":2, "upper_middle":3, "lower_middle":4,
            "low":5, "lowest":6, "breeze":0xC, "circulate":0xD,
            "off":0xE, "auto":0xF,
        },
        swing_h={
            "wide":0xA3, "left_max":0xA8, "left":0xA9, "middle":0xAA,
            "right":0xAB, "right_max":0xAC, "auto":0xBE, "off":0xBF,
        },
        specials={
            "humidity_off":  ("Tắt hút ẩm",      "humidity=0"),
            "humidity_low":  ("Hút ẩm thấp",      "humidity=45"),
            "humidity_med":  ("Hút ẩm vừa",       "humidity=50"),
            "humidity_high": ("Hút ẩm cao",        "humidity=55"),
            "humidity_auto": ("Hút ẩm tự động",    "humidity=0xFF"),
        },
        features=["power", "swing_v", "swing_h", "powerful", "quiet", "econo",
                  "mold", "clean", "purify", "eye", "eye_auto", "fresh_air",
                  "sleep_timer", "light", "beep"],
    )

# ----- DAIKIN64 (64-bit) -----
def gen_daikin64():
    return _state("DAIKIN64", 64, 8,
        modes={"dry":1, "cool":2, "fan":4, "heat":8, "auto":0},
        fans={"auto":1, "low":8, "med":4, "high":2, "quiet":9, "turbo":3},
        tmin=16, tmax=30,
        swing_v={"on":1, "off":0},
        features=["power", "swing_v", "sleep", "turbo", "quiet", "timer"],
    )

# ----- DAIKIN128 (128-bit) -----
def gen_daikin128():
    return _state("DAIKIN128", 128, 16,
        modes={"dry":1, "cool":2, "fan":4, "heat":8, "auto":10},
        fans={"auto":1, "high":2, "powerful":3, "med":4, "low":8, "quiet":9},
        tmin=16, tmax=30,
        swing_v={"on":1, "off":0},
        features=["power", "swing_v", "sleep", "econo", "light", "powerful",
                  "quiet", "ceiling", "wall", "timer"],
    )

# ----- DAIKIN152 (152-bit) -----
def gen_daikin152():
    return _state("DAIKIN152", 152, 19,
        modes={"auto":0, "dry":2, "cool":3, "heat":4, "fan":6},
        fans={"auto":10, "min":1, "med":3, "max":5, "quiet":11},
        tmin=10, tmax=32,
        swing_v={"on":0xF, "off":0},
        features=["power", "swing_v", "powerful", "quiet", "econo",
                  "comfort", "sensor"],
    )

# ----- DAIKIN160 (160-bit) -----
def gen_daikin160():
    return _state("DAIKIN160", 160, 20,
        modes={"auto":0b111, "cool":0b011, "heat":0b100, "fan":0b110, "dry":0b010},
        fans={"auto":0b1010, "min":1, "low":2, "med":3, "high":5},
        tmin=10, tmax=32,
        swing_v={
            "lowest":1, "low":2, "middle":3, "high":4, "highest":5, "auto":0xF,
        },
        features=["power", "swing_v"],
    )

# ----- DAIKIN176 (176-bit) -----
def gen_daikin176():
    return _state("DAIKIN176", 176, 22,
        modes={"auto":0, "dry":2, "cool":3, "heat":4, "fan":6},
        fans={"auto":10, "min":1, "med":3, "max":5},
        tmin=10, tmax=32,
        swing_h={"auto":5, "off":6},
        features=["power", "swing_h"],
    )

# ----- DAIKIN200 (200-bit) -----
def gen_daikin200():
    return _state("DAIKIN200", 200, 25,
        modes={"auto":0, "dry":2, "cool":3, "heat":4, "fan":6},
        fans={"auto":10, "min":1, "med":3, "max":5},
        tmin=10, tmax=32,
        swing_v={"on":0xF, "off":0},
        features=["power", "swing_v"],
    )

# ----- DAIKIN216 (216-bit) -----
def gen_daikin216():
    return _state("DAIKIN216", 216, 27,
        modes={"auto":0, "dry":2, "cool":3, "heat":4, "fan":6},
        fans={"auto":10, "min":1, "med":3, "max":5, "quiet":11},
        tmin=10, tmax=32,
        swing_v={"on":0xF, "off":0},
        features=["power", "swing_v", "swing_h", "powerful", "quiet"],
    )

# ----- PANASONIC_AC (216-bit) -----
# From ir_Panasonic.h: 6 swingV, 6 swingH
def gen_panasonic():
    return _state("PANASONIC_AC", 216, 27,
        modes={"auto":0, "dry":2, "cool":3, "heat":4, "fan":6},
        fans={"auto":7, "min":0, "low":1, "med":2, "high":3, "max":4},
        tmin=16, tmax=30,
        swing_v={
            "highest":1, "high":2, "middle":3, "low":4, "lowest":5, "auto":0xF,
        },
        swing_h={
            "middle":6, "full_left":9, "left":0xA, "right":0xB,
            "full_right":0xC, "auto":0xD,
        },
        features=["power", "swing_v", "swing_h", "quiet", "powerful", "ion",
                  "timer"],
    )

# ----- PANASONIC_AC32 (32-bit) -----
# From ir_Panasonic.h: mode values different from 216-bit version
def gen_panasonic32():
    return _state("PANASONIC_AC32", 32, 4,
        modes={"fan":1, "cool":2, "dry":3, "heat":4, "auto":6},
        fans={"min":2, "low":3, "med":4, "high":5, "max":6, "auto":0xF},
        tmin=16, tmax=30,
        swing_v={"auto":7},
        features=["power_toggle", "swing_v"],
    )

# ----- TOSHIBA_AC (72-bit) -----
# From ir_Toshiba.h: SwingV positions, eco/turbo byte
def gen_toshiba():
    return _state("TOSHIBA_AC", 72, 9,
        modes={"auto":0, "cool":1, "dry":2, "heat":3, "fan":4},
        fans={"auto":0, "min":1, "med":3, "max":5},
        tmin=17, tmax=30,
        swing_v={"step":0, "on":1, "off":2, "toggle":4},
        specials={
            "turbo_on":  ("Bật Turbo",      "eco_turbo=1"),
            "econo_on":  ("Bật Tiết kiệm",  "eco_turbo=3"),
        },
        features=["power", "swing_v", "turbo", "econo", "filter"],
    )

# ----- MITSUBISHI_AC (144-bit) -----
# From ir_Mitsubishi.h: 7 swingV, 8 swingH, iSave, direct/indirect
def gen_mitsubishi():
    return _state("MITSUBISHI_AC", 144, 18,
        modes={"heat":1, "dry":2, "cool":3, "auto":4, "fan":7},
        fans={"auto":0, "low":1, "med":2, "high":3, "max":5, "quiet":6},
        tmin=16, tmax=31,
        swing_v={
            "auto":0, "highest":1, "high":2, "middle":3,
            "low":4, "lowest":5, "swing":7,
        },
        swing_h={
            "left_max":1, "left":2, "middle":3, "right":4,
            "right_max":5, "wide":6, "auto":8,
        },
        specials={
            "isave_10c":  ("Sưởi 10°C iSave",      "special mode"),
            "direct":     ("Gió trực tiếp",          "direct_indirect=3"),
            "indirect":   ("Gió gián tiếp",          "direct_indirect=1"),
        },
        features=["power", "swing_v", "swing_h", "isee", "econo",
                  "natural_flow", "10cheat", "weekly_timer", "absense_detect"],
    )

# ----- MITSUBISHI112 (112-bit) -----
def gen_mitsubishi112():
    return _state("MITSUBISHI112", 112, 14,
        modes={"heat":1, "dry":2, "cool":3, "auto":7},
        fans={"min":2, "low":3, "med":5, "max":0, "quiet":6, "auto":0},
        tmin=16, tmax=31,
        swing_v={
            "highest":1, "high":2, "middle":3, "low":4, "lowest":5, "auto":7,
        },
        swing_h={
            "left_max":1, "left":2, "middle":3, "right":4,
            "right_max":5, "wide":8, "auto":0b1100,
        },
        features=["power", "swing_v", "swing_h", "quiet"],
    )

# ----- MITSUBISHI136 (136-bit) -----
# From ir_Mitsubishi.h: mode values are different!
def gen_mitsubishi136():
    return _state("MITSUBISHI136", 136, 17,
        modes={"fan":0, "cool":1, "heat":2, "auto":3, "dry":5},
        fans={"min":0, "low":1, "med":2, "max":3, "auto":0},
        tmin=17, tmax=30,
        swing_v={
            "lowest":0, "low":1, "high":2, "highest":3, "auto":0b1100,
        },
        features=["power", "swing_v", "quiet"],
    )

# ----- MITSUBISHI_HEAVY_88 (88-bit) -----
# From ir_MitsubishiHeavy.h: 7 swingV, 10 swingH
def gen_mheavy88():
    return _state("MITSUBISHI_HEAVY_88", 88, 11,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "low":2, "med":3, "high":4, "turbo":6, "econo":7},
        tmin=17, tmax=31,
        swing_v={
            "off":0, "highest":6, "high":1, "middle":3, "low":5,
            "lowest":7, "auto":4,
        },
        swing_h={
            "off":0, "auto":8, "left_max":1, "left":5, "middle":9,
            "right":0xD, "right_max":2, "right_left":0xA, "left_right":6, "3d":0xE,
        },
        features=["power", "swing_v", "swing_h", "turbo", "econo", "3d", "clean"],
    )

# ----- MITSUBISHI_HEAVY_152 (152-bit) -----
# From ir_MitsubishiHeavy.h: 7 swingV, 9 swingH
def gen_mheavy152():
    return _state("MITSUBISHI_HEAVY_152", 152, 19,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "low":1, "med":2, "high":3, "max":4, "econo":6, "turbo":8},
        tmin=17, tmax=31,
        swing_v={
            "auto":0, "highest":1, "high":2, "middle":3,
            "low":4, "lowest":5, "off":6,
        },
        swing_h={
            "auto":0, "left_max":1, "left":2, "middle":3, "right":4,
            "right_max":5, "right_left":6, "left_right":7, "off":8,
        },
        features=["power", "swing_v", "swing_h", "turbo", "econo", "3d",
                  "clean", "filter", "night", "silent"],
    )

# ----- SHARP_AC (104-bit) -----
# From ir_Sharp.h: 7 power_special values, 8 swing_v positions, special_types
def gen_sharp():
    return _state("SHARP_AC", 104, 13,
        modes={"auto":0, "cool":2, "heat":1, "dry":3},
        fans={"auto":2, "min":4, "med":3, "high":5, "max":7},
        tmin=15, tmax=30,
        swing_v={
            "ignore":0, "high":1, "off":2, "mid":3, "low":4,
            "last":5, "coanda":6, "toggle":7,
        },
        specials={
            "power_off":            ("Tắt nguồn",               "power_special=2"),
            "power_on":             ("Bật nguồn",               "power_special=3"),
            "power_on_from_off":    ("Bật từ tắt",              "power_special=1"),
            "turbo_special":        ("Turbo",                    "special_type=0x01"),
            "econo_special":        ("Tiết kiệm",               "special_type=0x04"),
            "fan_special":          ("Quạt",                     "special_type=0x05"),
            "swing_special":        ("Đảo gió",                 "special_type=0x06"),
        },
        features=["power", "swing_v", "ion", "clean", "turbo", "econo", "light"],
    )

# ----- FUJITSU_AC (128-bit, but short cmds are 56-bit) -----
# From ir_Fujitsu.h: 9 short command codes, 4 swing positions
def gen_fujitsu():
    return _state("FUJITSU_AC", 128, 16,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "high":1, "med":2, "low":3, "quiet":4},
        tmin=16, tmax=30,
        swing_v={"off":0, "vert":1, "horiz":2, "both":3},
        specials={
            "turn_off":         ("Tắt nguồn",                "cmd=0x02, short 7-byte"),
            "turn_on":          ("Bật nguồn",                 "cmd=0x01, short 7-byte"),
            "stay_on":          ("Giữ nguyên",                "cmd=0x00, short 7-byte"),
            "econo":            ("Tiết kiệm",                 "cmd=0x09, short 7-byte"),
            "powerful":         ("Powerful",                   "cmd=0x39, short 7-byte"),
            "step_vert":        ("Bước gió dọc",              "cmd=0x6C, short 7-byte"),
            "toggle_swing_v":   ("Đảo gió dọc toggle",        "cmd=0x6D, short 7-byte"),
            "step_horiz":       ("Bước gió ngang",             "cmd=0x79, short 7-byte"),
            "toggle_swing_h":   ("Đảo gió ngang toggle",      "cmd=0x7A, short 7-byte"),
        },
        features=["power", "swing_v", "swing_h", "powerful", "econo",
                  "clean", "filter", "10cheat", "outside_quiet", "fahrenheit"],
        timer_types={"stop":0, "sleep":1, "off":2, "on":3},
    )

# ----- HITACHI_AC (224-bit) -----
def gen_hitachi():
    return _state("HITACHI_AC", 224, 28,
        modes={"auto":2, "heat":3, "cool":4, "dry":5, "fan":0xC},
        fans={"auto":1, "low":2, "med":3, "high":5},
        tmin=16, tmax=32,
        features=["power", "swing_v", "swing_h"],
    )

# ----- HITACHI_AC1 (104-bit) -----
# From ir_Hitachi.h: toggle-based, sleep modes
def gen_hitachi1():
    return _state("HITACHI_AC1", 104, 13,
        modes={"dry":2, "fan":4, "cool":6, "heat":9, "auto":14},
        fans={"auto":1, "high":2, "med":4, "low":8},
        tmin=16, tmax=32,
        specials={
            "swing_toggle": ("Đảo gió toggle",  "swing_toggle bit"),
            "power_toggle": ("Nguồn toggle",     "power_toggle bit"),
        },
        features=["power", "power_toggle", "swing_v", "swing_h",
                  "swing_toggle", "sleep"],
        sleep_modes={"off":0, "mode1":1, "mode2":2, "mode3":3, "mode4":4},
    )

# ----- HITACHI_AC3 (216-bit) -----
def gen_hitachi3():
    return _state("HITACHI_AC3", 216, 27,
        modes={"fan":1, "auto":3, "cool":4, "dry":5, "heat":6},
        fans={"auto":5, "min":1, "low":2, "med":3, "high":4, "max":6},
        tmin=16, tmax=32,
        features=["power", "swing_v"],
    )

# ----- HITACHI_AC264 (264-bit) -----
def gen_hitachi264():
    return _state("HITACHI_AC264", 264, 33,
        modes={"fan":1, "auto":3, "cool":4, "dry":5, "heat":6},
        fans={"auto":5, "min":1, "low":2, "med":3, "high":4, "max":6},
        tmin=16, tmax=32,
        features=["power", "swing_v"],
    )

# ----- HITACHI_AC296 (296-bit) -----
# From ir_Hitachi.h: special modes like quick_laundry, condensation_control
def gen_hitachi296():
    return _state("HITACHI_AC296", 296, 37,
        modes={"cool":3, "dry_cool":4, "dehumidify":5, "heat":6, "auto":7,
               "auto_dehumidify":9, "quick_laundry":10, "condensation_control":12},
        fans={"silent":1, "low":2, "med":3, "high":4, "auto":5},
        tmin=16, tmax=31,
        features=["power"],
    )

# ----- HITACHI_AC344 (344-bit) -----
# From ir_Hitachi.h: 6 swingH positions
def gen_hitachi344():
    return _state("HITACHI_AC344", 344, 43,
        modes={"auto":2, "heat":6, "cool":4, "dry":5, "fan":1},
        fans={"auto":5, "min":1, "low":2, "med":3, "high":4, "max":6},
        tmin=16, tmax=32,
        swing_v={"auto":1, "off":0},
        swing_h={"auto":0, "right_max":1, "right":2, "middle":3,
                 "left":4, "left_max":5},
        features=["power", "swing_v", "swing_h"],
    )

# ----- HITACHI_AC424 (424-bit) -----
# From ir_Hitachi.h: button codes
def gen_hitachi424():
    return _state("HITACHI_AC424", 424, 53,
        modes={"fan":1, "cool":3, "dry":5, "heat":6},
        fans={"auto":5, "min":1, "low":2, "med":3, "high":4, "max":6},
        tmin=16, tmax=32,
        specials={
            "button_power":     ("Nút Nguồn",       "button=0x13"),
            "button_fan":       ("Nút Quạt",         "button=0x42"),
            "button_temp_down": ("Nút Hạ nhiệt",     "button=0x43"),
            "button_temp_up":   ("Nút Tăng nhiệt",   "button=0x44"),
            "button_swing_v":   ("Nút Gió dọc",      "button=0x81"),
            "button_swing_h":   ("Nút Gió ngang",    "button=0x8C"),
        },
        features=["power", "swing_v", "swing_h"],
    )

# ----- ELECTRA_AC (104-bit) -----
# From ir_Electra.h: light toggle values, sensor
def gen_electra():
    return _state("ELECTRA_AC", 104, 13,
        modes={"auto":0, "cool":1, "dry":2, "heat":4, "fan":6},
        fans={"auto":5, "low":3, "med":2, "high":1},
        tmin=16, tmax=32,
        swing_v={"on":0, "off":7},
        specials={
            "light_toggle_on":  ("Bật đèn",  "light_toggle=0x15"),
            "light_toggle_off": ("Tắt đèn",  "light_toggle=0x08"),
        },
        features=["power", "swing_v", "swing_h", "clean", "light",
                  "turbo", "quiet", "ifeel", "sensor"],
    )

# ----- HAIER_AC (72-bit) -----
# From ir_Haier.h: command byte, 4 swing positions
def gen_haier():
    return _state("HAIER_AC", 72, 9,
        modes={"auto":0, "cool":1, "dry":2, "heat":3, "fan":4},
        fans={"auto":0, "low":1, "med":2, "high":3},
        tmin=16, tmax=30,
        swing_v={"off":0, "up":1, "down":2, "change":3},
        specials={
            "cmd_off":          ("Tắt nguồn",        "command=0"),
            "cmd_on":           ("Bật nguồn",         "command=1"),
            "cmd_mode":         ("Đổi chế độ",        "command=2"),
            "cmd_fan":          ("Đổi tốc quạt",      "command=3"),
            "cmd_temp_up":      ("Tăng nhiệt",        "command=6"),
            "cmd_temp_down":    ("Giảm nhiệt",        "command=7"),
            "cmd_sleep":        ("Chế độ ngủ",         "command=8"),
            "cmd_timer_set":    ("Đặt hẹn giờ",       "command=9"),
            "cmd_timer_cancel": ("Hủy hẹn giờ",       "command=10"),
            "cmd_health":       ("Sức khỏe",           "command=12"),
            "cmd_swing":        ("Đảo gió",            "command=13"),
        },
        features=["power", "swing_v", "sleep", "health", "timer"],
    )

# ----- HAIER_AC_YRW02 (112-bit) -----
# From ir_Haier.h: 6 swingV, 7 swingH, 12 button codes
def gen_haier_yrw02():
    return _state("HAIER_AC_YRW02", 112, 14,
        modes={"auto":0, "cool":1, "dry":2, "heat":4, "fan":6},
        fans={"auto":5, "low":3, "med":2, "high":1},
        tmin=16, tmax=30,
        swing_v={"off":0, "top":1, "middle":2, "bottom":3, "down":0xA, "auto":0xC},
        swing_h={"middle":0, "left_max":3, "left":4, "right":5,
                 "right_max":6, "auto":7},
        specials={
            "btn_power":     ("Nút Nguồn",          "button=5"),
            "btn_mode":      ("Nút Chế độ",          "button=6"),
            "btn_fan":       ("Nút Quạt",             "button=4"),
            "btn_temp_up":   ("Nút Tăng nhiệt",      "button=0"),
            "btn_temp_down": ("Nút Giảm nhiệt",      "button=1"),
            "btn_swing_v":   ("Nút Gió dọc",          "button=2"),
            "btn_swing_h":   ("Nút Gió ngang",        "button=3"),
            "btn_health":    ("Nút Sức khỏe",         "button=7"),
            "btn_turbo":     ("Nút Turbo",             "button=8"),
            "btn_sleep":     ("Nút Ngủ",               "button=11"),
            "btn_timer":     ("Nút Hẹn giờ",           "button=16"),
            "btn_lock":      ("Nút Khóa",              "button=20"),
        },
        features=["power", "swing_v", "swing_h", "sleep", "health", "turbo",
                  "quiet", "lock", "fahrenheit", "timer"],
    )

# ----- HAIER_AC176 (176-bit) -----
def gen_haier176():
    return _state("HAIER_AC176", 176, 22,
        modes={"auto":0, "cool":1, "dry":2, "heat":4, "fan":6},
        fans={"auto":5, "low":3, "med":2, "high":1},
        tmin=16, tmax=30,
        swing_v={"off":0, "top":1, "middle":2, "bottom":3, "down":0xA,
                 "auto":0xC},
        swing_h={"middle":0, "left_max":3, "left":4, "right":5,
                 "right_max":6, "auto":7},
        specials={
            "btn_power":  ("Nút Nguồn",  "button=5"),
            "btn_turbo":  ("Nút Turbo",   "button=8"),
            "btn_sleep":  ("Nút Ngủ",     "button=11"),
            "btn_health": ("Nút Sức khỏe","button=7"),
        },
        features=["power", "swing_v", "swing_h", "sleep", "health", "turbo",
                  "quiet", "lock", "fahrenheit", "timer"],
    )

# ----- HAIER_AC160 (160-bit) -----
# From ir_Haier.h: 8 swingV positions, aux_heating, clean, light
def gen_haier160():
    return _state("HAIER_AC160", 160, 20,
        modes={"auto":0, "cool":1, "dry":2, "heat":4, "fan":6},
        fans={"auto":5, "low":3, "med":2, "high":1},
        tmin=16, tmax=30,
        swing_v={
            "off":0, "top":1, "highest":2, "lowest":3, "high":4,
            "middle":6, "low":8, "auto":12,
        },
        specials={
            "btn_clean":       ("Nút Làm sạch",  "button=25"),
            "btn_light":       ("Nút Đèn",        "button=21"),
            "btn_aux_heating": ("Nút Sưởi phụ",   "button=22"),
        },
        features=["power", "swing_v", "sleep", "health", "turbo", "quiet",
                  "clean", "aux_heating", "light", "lock"],
    )

# ----- WHIRLPOOL_AC (168-bit) -----
# From ir_Whirlpool.h: 12 command codes, 6th sense
def gen_whirlpool():
    return _state("WHIRLPOOL_AC", 168, 21,
        modes={"heat":0, "auto":1, "cool":2, "dry":3, "fan":4},
        fans={"auto":0, "high":1, "med":2, "low":3},
        tmin=18, tmax=32,
        specials={
            "cmd_light":     ("Đèn",           "command=0x00"),
            "cmd_power":     ("Nguồn",          "command=0x01"),
            "cmd_temp":      ("Nhiệt độ",       "command=0x02"),
            "cmd_sleep":     ("Ngủ",             "command=0x03"),
            "cmd_super":     ("Super/Turbo",     "command=0x04"),
            "cmd_on_timer":  ("Hẹn bật",         "command=0x05"),
            "cmd_mode":      ("Chế độ",          "command=0x06"),
            "cmd_swing":     ("Đảo gió",         "command=0x07"),
            "cmd_ifeel":     ("iFeel",            "command=0x0D"),
            "cmd_fan":       ("Tốc quạt",         "command=0x11"),
            "cmd_6th_sense": ("6th Sense",        "command=0x17"),
            "cmd_off_timer": ("Hẹn tắt",          "command=0x1D"),
        },
        features=["power", "swing_v", "light", "sleep", "super",
                  "ifeel", "6th_sense", "timer"],
    )

# ----- NEOCLIMA (96-bit) -----
# From ir_Neoclima.h: 18 button codes, many features
def gen_neoclima():
    return _state("NEOCLIMA", 96, 12,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "high":1, "med":2, "low":3},
        tmin=16, tmax=32,
        swing_v={"on":1, "off":2},
        specials={
            "btn_power":     ("Nút Nguồn",       "button=0"),
            "btn_mode":      ("Nút Chế độ",       "button=1"),
            "btn_temp_up":   ("Nút Tăng nhiệt",   "button=2"),
            "btn_temp_down": ("Nút Giảm nhiệt",   "button=3"),
            "btn_swing":     ("Nút Đảo gió",      "button=4"),
            "btn_fan":       ("Nút Quạt",          "button=5"),
            "btn_airflow":   ("Nút Luồng gió",    "button=7"),
            "btn_hold":      ("Nút Giữ",           "button=8"),
            "btn_sleep":     ("Nút Ngủ",            "button=9"),
            "btn_turbo":     ("Nút Turbo",          "button=0xA"),
            "btn_light":     ("Nút Đèn",            "button=0xB"),
            "btn_econo":     ("Nút Tiết kiệm",     "button=0xD"),
            "btn_eye":       ("Nút Eye",             "button=0xE"),
            "btn_follow":    ("Nút Follow",          "button=0x13"),
            "btn_ion":       ("Nút Ion",              "button=0x14"),
            "btn_fresh":     ("Nút Fresh",            "button=0x15"),
            "btn_8cheat":    ("Nút Sưởi 8°C",        "button=0x1D"),
            "btn_temp_unit": ("Nút °C/°F",            "button=0x1E"),
        },
        features=["power", "swing_v", "swing_h", "sleep", "turbo", "econo",
                  "fresh", "hold", "ion", "light", "8cheat", "eye", "follow",
                  "fahrenheit"],
    )

# ----- KELVINATOR (128-bit) -----
# From ir_Kelvinator.h: 10 swingV positions, multiple toggles
def gen_kelvinator():
    return _state("KELVINATOR", 128, 16,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "min":1, "low":2, "med":3, "high":4, "max":5},
        tmin=16, tmax=30,
        swing_v={
            "off":0, "auto":1, "highest":2, "upper_middle":3,
            "middle":4, "lower_middle":5, "lowest":6,
            "low_auto":7, "middle_auto":9, "high_auto":11,
        },
        features=["power", "swing_v", "swing_h", "turbo", "light",
                  "ion", "xfan", "quiet"],
    )

# ----- TCL112AC (112-bit) -----
# From ir_Tcl.h: 7 swingV positions
def gen_tcl112():
    return _state("TCL112AC", 112, 14,
        modes={"heat":1, "dry":2, "cool":3, "fan":7, "auto":8},
        fans={"auto":0, "quiet":1, "low":2, "med":3, "high":5},
        tmin=16, tmax=31,
        swing_v={
            "off":0, "highest":1, "high":2, "middle":3,
            "low":4, "lowest":5, "on":7,
        },
        features=["power", "swing_v", "swing_h", "turbo", "light", "econo",
                  "health", "quiet", "half_degree", "timer"],
    )

# ----- TCL96AC (96-bit) -----
def gen_tcl96():
    return _state("TCL96AC", 96, 12,
        modes={"cool":0, "dry":1, "fan":2, "heat":3, "auto":4},
        fans={"auto":0, "low":2, "med":3, "high":5},
        tmin=16, tmax=31,
        features=["power", "swing_v", "turbo", "light", "econo", "health"],
    )

# ----- CORONA_AC (96-bit) -----
# From ir_Corona.h: mode values: Heat=0, Dry=1, Cool=2, Fan=3
def gen_corona():
    return _state("CORONA_AC", 96, 12,
        modes={"heat":0, "dry":1, "cool":2, "fan":3},
        fans={"auto":0, "low":1, "med":2, "high":3},
        tmin=17, tmax=30,
        features=["power", "power_button", "econo", "swing_v_toggle", "timer"],
    )

# ----- SANYO_AC (152-bit) -----
def gen_sanyo():
    return _state("SANYO_AC", 152, 19,
        modes={"auto":0, "heat":1, "cool":2, "dry":3, "fan":4},
        fans={"auto":0, "high":1, "low":2, "lowest":3},
        tmin=16, tmax=30,
        swing_v={"auto":1, "off":0},
        features=["power", "swing_v", "sleep", "sensor", "beep"],
    )

# ----- SANYO_AC152 -----
def gen_sanyo152():
    return _state("SANYO_AC152", 152, 19,
        modes={"auto":0, "heat":1, "cool":2, "dry":3, "fan":4},
        fans={"auto":0, "high":1, "low":2, "lowest":3},
        tmin=16, tmax=30,
        swing_v={"auto":1, "off":0},
        features=["power", "swing_v"],
    )

# ----- ARGO (128-bit) -----
def gen_argo():
    return _state("ARGO", 128, 16,
        modes={"cool":0, "dry":1, "heat":2, "fan":3, "auto":4},
        fans={"auto":0, "low":1, "med":2, "high":3},
        tmin=10, tmax=32,
        features=["power", "turbo", "night", "econo", "filter", "light", "ifeel"],
    )

# ----- AMCOR (64-bit) -----
def gen_amcor():
    return _state("AMCOR", 64, 8,
        modes={"cool":1, "heat":2, "fan":3, "dry":4, "auto":5},
        fans={"auto":0, "min":1, "low":2, "med":3, "high":4, "max":5},
        tmin=12, tmax=32,
        features=["power", "max"],
    )

# ----- BOSCH144 (144-bit) -----
# From ir_Bosch.h: fan uses combined 9-bit Fan values (3 bits fan + position)
def gen_bosch144():
    return _state("BOSCH144", 144, 18,
        modes={"cool":0, "auto":5, "heat":6, "dry":3, "fan":2},
        fans={"auto":0, "low":1, "med":2, "high":3, "max":4},
        tmin=16, tmax=30,
        features=["power", "quiet", "fahrenheit"],
    )

# ----- RHOSS (96-bit) -----
def gen_rhoss():
    return _state("RHOSS", 96, 12,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "min":1, "low":2, "med":3, "max":4},
        tmin=16, tmax=30,
        swing_v={"on":1, "off":0},
        features=["power", "swing_v"],
    )

# ----- MIRAGE (120-bit) -----
def gen_mirage():
    return _state("MIRAGE", 120, 15,
        modes={"cool":1, "dry":2, "fan":3, "heat":4, "auto":5},
        fans={"auto":0, "low":1, "med":2, "high":3},
        tmin=16, tmax=32,
        swing_v={"on":1, "off":0},
        features=["power", "swing_v", "turbo", "light", "sleep", "clean",
                  "ifeel"],
    )

# ----- TRUMA (104-bit) -----
def gen_truma():
    return _state("TRUMA", 104, 13,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "low":1, "med":2, "high":3},
        tmin=16, tmax=32,
        features=["power", "quiet"],
    )

# ----- YORK (136-bit) -----
def gen_york():
    return _state("YORK", 136, 17,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "low":1, "med":2, "high":3},
        tmin=18, tmax=32,
        swing_v={"on":1, "off":0},
        features=["power", "swing_v"],
    )

# ----- VOLTAS (80-bit) -----
def gen_voltas():
    return _state("VOLTAS", 80, 10,
        modes={"heat":0, "fan":2, "dry":3, "cool":4, "auto":5},
        fans={"auto":0, "low":1, "med":2, "high":4},
        tmin=16, tmax=30,
        swing_v={"on":1, "off":0},
        swing_h={"on":1, "off":0},
        features=["power", "swing_v", "swing_h", "turbo", "light",
                  "sleep", "econo"],
    )

# ----- TROTEC (96-bit) -----
def gen_trotec():
    return _state("TROTEC", 96, 12,
        modes={"cool":1, "dry":2, "fan":3},
        fans={"low":1, "med":2, "high":3},
        tmin=18, tmax=32,
        features=["power", "sleep", "timer"],
    )

# ----- TROTEC_3550 (96-bit) -----
def gen_trotec3550():
    return _state("TROTEC_3550", 96, 12,
        modes={"cool":1, "dry":2, "fan":3, "auto":4},
        fans={"low":1, "med":2, "high":3},
        tmin=16, tmax=31,
        swing_v={"on":1, "off":0},
        features=["power", "swing_v", "sleep", "timer"],
    )

# ----- AIRTON (56-bit) -----
# From ir_Airton.h: mode Auto=0, Cool=1, Dry=2, Fan=3, Heat=4
def gen_airton():
    return _state("AIRTON", 56, 7,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "min":1, "low":2, "med":3, "high":4, "max":5},
        tmin=16, tmax=31,
        swing_v={"on":1, "off":0},
        features=["power", "swing_v", "turbo", "econo", "sleep", "health",
                  "light"],
    )

# ----- KELON168 (168-bit) -----
def gen_kelon168():
    return _state("KELON168", 168, 21,
        modes={"auto":0, "cool":1, "dry":2, "heat":3, "fan":4},
        fans={"auto":0, "low":1, "med":2, "high":3},
        tmin=18, tmax=32,
        swing_v={"on":1, "off":0},
        features=["power", "swing_v", "turbo", "sleep", "timer"],
    )

# ----- CARRIER_AC128 (128-bit) -----
def gen_carrier128():
    return _state("CARRIER_AC128", 128, 16,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "low":1, "med":2, "high":3},
        tmin=17, tmax=30,
        swing_v={"on":1, "off":0},
        features=["power", "swing_v"],
    )

# ----- TECHNIBEL_AC (56-bit) -----
def gen_technibel():
    return _state("TECHNIBEL_AC", 56, 7,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "low":1, "med":2, "high":3},
        tmin=16, tmax=31,
        swing_v={"on":1, "off":0},
        features=["power", "swing_v", "sleep", "timer"],
    )

# ----- TEKNOPOINT (112-bit) -----
def gen_teknopoint():
    return _state("TEKNOPOINT", 112, 14,
        modes={"auto":0, "cool":1, "dry":2, "fan":3, "heat":4},
        fans={"auto":0, "low":1, "med":2, "high":3},
        tmin=16, tmax=30,
        swing_v={"on":1, "off":0},
        features=["power", "swing_v", "sleep", "turbo"],
    )


# ============================================================
# REGISTRY
# ============================================================

VALUE_GENERATORS = {
    "COOLIX": generate_coolix,
    "LG": generate_lg,
    "MIDEA": generate_midea,
    "TECO": generate_teco,
    "TRANSCOLD": generate_transcold,
    "VESTEL_AC": generate_vestel,
    "GOODWEATHER": generate_goodweather,
    "DELONGHI_AC": generate_delonghi,
    "CARRIER_AC64": generate_carrier_ac64,
}

STATE_GENERATORS = {
    "GREE": gen_gree,
    "SAMSUNG_AC": gen_samsung,
    "DAIKIN": gen_daikin,
    "DAIKIN2": gen_daikin2,
    "DAIKIN64": gen_daikin64,
    "DAIKIN128": gen_daikin128,
    "DAIKIN152": gen_daikin152,
    "DAIKIN160": gen_daikin160,
    "DAIKIN176": gen_daikin176,
    "DAIKIN200": gen_daikin200,
    "DAIKIN216": gen_daikin216,
    "PANASONIC_AC": gen_panasonic,
    "PANASONIC_AC32": gen_panasonic32,
    "TOSHIBA_AC": gen_toshiba,
    "MITSUBISHI_AC": gen_mitsubishi,
    "MITSUBISHI112": gen_mitsubishi112,
    "MITSUBISHI136": gen_mitsubishi136,
    "MITSUBISHI_HEAVY_88": gen_mheavy88,
    "MITSUBISHI_HEAVY_152": gen_mheavy152,
    "SHARP_AC": gen_sharp,
    "FUJITSU_AC": gen_fujitsu,
    "HITACHI_AC": gen_hitachi,
    "HITACHI_AC1": gen_hitachi1,
    "HITACHI_AC3": gen_hitachi3,
    "HITACHI_AC264": gen_hitachi264,
    "HITACHI_AC296": gen_hitachi296,
    "HITACHI_AC344": gen_hitachi344,
    "HITACHI_AC424": gen_hitachi424,
    "ELECTRA_AC": gen_electra,
    "HAIER_AC": gen_haier,
    "HAIER_AC_YRW02": gen_haier_yrw02,
    "HAIER_AC176": gen_haier176,
    "HAIER_AC160": gen_haier160,
    "WHIRLPOOL_AC": gen_whirlpool,
    "NEOCLIMA": gen_neoclima,
    "KELVINATOR": gen_kelvinator,
    "TCL112AC": gen_tcl112,
    "TCL96AC": gen_tcl96,
    "CORONA_AC": gen_corona,
    "SANYO_AC": gen_sanyo,
    "SANYO_AC152": gen_sanyo152,
    "ARGO": gen_argo,
    "AMCOR": gen_amcor,
    "BOSCH144": gen_bosch144,
    "RHOSS": gen_rhoss,
    "MIRAGE": gen_mirage,
    "TRUMA": gen_truma,
    "YORK": gen_york,
    "VOLTAS": gen_voltas,
    "TROTEC": gen_trotec,
    "TROTEC_3550": gen_trotec3550,
    "AIRTON": gen_airton,
    "KELON168": gen_kelon168,
    "CARRIER_AC128": gen_carrier128,
    "TECHNIBEL_AC": gen_technibel,
    "TEKNOPOINT": gen_teknopoint,
}


# ============================================================
# MAIN
# ============================================================

def main():
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ac_presets")
    os.makedirs(out_dir, exist_ok=True)

    stats = []

    print("=" * 70)
    print("VALUE-BASED PROTOCOLS (exact hex values)")
    print("=" * 70)
    for name, func in VALUE_GENERATORS.items():
        try:
            p = func()
            fname = f"{name.lower()}_full_preset.json"
            with open(os.path.join(out_dir, fname), "w", encoding="utf-8") as f:
                json.dump(p, f, ensure_ascii=False, indent=2)
            ns = len(p.get("special_commands", {}))
            nc = len(p.get("commands", {}))
            nf = len(p.get("features", {}))
            nsv = len(p.get("swing_v_positions", {}))
            nsh = len(p.get("swing_h_positions", {}))
            total = ns + nc + nsv + nsh
            stats.append((name, "value", ns, nc, nf, nsv, nsh, total))
            print(f"  [OK] {name:20s} => {fname}")
            print(f"       {ns} special + {nc} commands + {nf} features + "
                  f"{nsv} swingV + {nsh} swingH = {total} entries")
        except Exception as e:
            print(f"  [ERR] {name}: {e}")
            traceback.print_exc()

    print()
    print("=" * 70)
    print("STATE-BASED PROTOCOLS (parameter presets + full features)")
    print("=" * 70)
    for name, func in STATE_GENERATORS.items():
        try:
            p = func()
            fname = f"{name.lower()}_full_preset.json"
            with open(os.path.join(out_dir, fname), "w", encoding="utf-8") as f:
                json.dump(p, f, ensure_ascii=False, indent=2)
            ns = len(p.get("special_commands", {}))
            nc = len(p.get("commands", {}))
            nf = len(p.get("features", {}))
            nsv = len(p.get("swing_v_positions", {}))
            nsh = len(p.get("swing_h_positions", {}))
            total = ns + nc + nsv + nsh
            stats.append((name, "state", ns, nc, nf, nsv, nsh, total))
            print(f"  [OK] {name:25s} => {fname}")
            print(f"       {ns} special + {nc} commands + {nf} features + "
                  f"{nsv} swingV + {nsh} swingH = {total} entries")
        except Exception as e:
            print(f"  [ERR] {name}: {e}")
            traceback.print_exc()

    # Summary
    print()
    print("=" * 70)
    print("TỔNG KẾT (SUMMARY)")
    print("=" * 70)
    total_files = len(stats)
    total_cmds = sum(s[3] for s in stats)
    total_sp = sum(s[2] for s in stats)
    total_feat = sum(s[4] for s in stats)
    total_sv = sum(s[5] for s in stats)
    total_sh = sum(s[6] for s in stats)
    total_all = sum(s[7] for s in stats)
    vp = [s for s in stats if s[1] == "value"]
    sp = [s for s in stats if s[1] == "state"]
    print(f"  Số file tạo được:       {total_files}")
    print(f"  Value-based protocols:   {len(vp)}")
    print(f"  State-based protocols:   {len(sp)}")
    print(f"  Tổng commands:           {total_cmds}")
    print(f"  Tổng special commands:   {total_sp}")
    print(f"  Tổng features:           {total_feat}")
    print(f"  Tổng swingV positions:   {total_sv}")
    print(f"  Tổng swingH positions:   {total_sh}")
    print(f"  TỔNG CỘNG entries:       {total_all}")

    print(f"\n  {'Protocol':<25} {'Type':<7} {'Spec':>5} {'Cmds':>6} {'Feat':>5} "
          f"{'SV':>4} {'SH':>4} {'Total':>6}")
    print(f"  {'-'*25} {'-'*7} {'-'*5} {'-'*6} {'-'*5} {'-'*4} {'-'*4} {'-'*6}")
    for n, t, ns, nc, nf, nsv, nsh, tot in sorted(stats):
        print(f"  {n:<25} {t:<7} {ns:>5} {nc:>6} {nf:>5} {nsv:>4} {nsh:>4} {tot:>6}")


if __name__ == "__main__":
    main()
