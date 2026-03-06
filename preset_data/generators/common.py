"""
Common PresetBuilder – shared module for all per-protocol AC preset generators.

Feature value types:
  bool           → {"on": true, "off": false}
  enum           → {"name1": val, "name2": val, ...}
  toggle_command → fixed hex/int value sent to toggle the feature
  range          → min / max / unit
"""
import json, os

# ──────────────────────────────────────────
# Vietnamese labels
# ──────────────────────────────────────────
MODE_VI = {
    "cool": "Làm lạnh", "heat": "Sưởi ấm", "dry": "Hút ẩm",
    "auto": "Tự động", "fan": "Quạt", "off": "Tắt",
    "recycle": "Tuần hoàn", "sleep_mode": "Ngủ",
    "auto_dehumidify": "Tự động hút ẩm", "dry_cool": "Hút ẩm lạnh",
    "dehumidify": "Hút ẩm", "feel_cool": "Cảm lạnh", "feel_heat": "Cảm nóng",
    "quick_laundry": "Sấy nhanh", "condensation": "Chống đọng sương",
    "smart": "Thông minh", "ventilate": "Thông gió",
}
FAN_VI = {
    "auto": "Tự động", "auto0": "Tự động", "auto2": "Tự động 2",
    "min": "Nhẹ nhất", "lowest": "Nhẹ nhất", "low": "Nhẹ", "lower": "Hơi nhẹ",
    "med": "Vừa", "medium": "Vừa", "high": "Mạnh", "higher": "Hơi mạnh",
    "max": "Mạnh nhất", "highest": "Mạnh nhất",
    "turbo": "Turbo", "quiet": "Yên tĩnh", "silent": "Im lặng",
    "econo": "Tiết kiệm", "powerful": "Powerful",
    "auto_cool": "Tự động lạnh", "auto_hot": "Tự động nóng",
    "20pct": "20%", "40pct": "40%", "60pct": "60%", "80pct": "80%", "100pct": "100%",
}
SWING_V_VI = {
    "auto": "Tự động", "swing": "Quét", "off": "Tắt", "on": "Bật",
    "highest": "Cao nhất", "high": "Cao", "upper_middle": "Trên giữa",
    "middle": "Giữa", "lower_middle": "Dưới giữa", "low": "Thấp",
    "lowest": "Thấp nhất", "step": "Bước", "toggle": "Chuyển đổi",
    "up": "Lên", "down": "Xuống", "middle_up": "Giữa lên",
    "middle_down": "Giữa xuống", "down_auto": "Xuống tự động",
    "middle_auto": "Giữa tự động", "up_auto": "Lên tự động",
    "high_auto": "Cao tự động", "low_auto": "Thấp tự động",
    "coanda": "Coanda", "breeze": "Gió nhẹ", "circulate": "Tuần hoàn",
    "top": "Trên cùng", "bottom": "Dưới cùng", "change": "Thay đổi",
    "last_pos": "Vị trí cuối", "last": "Vị trí cuối",
    "mid": "Giữa", "fast": "Nhanh", "slow": "Chậm",
    "vert": "Dọc", "horiz": "Ngang", "both": "Cả hai",
    "ignore": "Bỏ qua",
}
SWING_H_VI = {
    "auto": "Tự động", "off": "Tắt", "middle": "Giữa",
    "left_max": "Trái tối đa", "left": "Trái", "right": "Phải",
    "right_max": "Phải tối đa", "wide": "Rộng",
    "left_right": "Trái-Phải", "right_left": "Phải-Trái",
    "3d": "3D", "full_left": "Trái hết", "full_right": "Phải hết",
}
FEAT_VI = {
    "power": "Nguồn", "power_toggle": "Nguồn (toggle)",
    "swing_v": "Đảo gió dọc", "swing_h": "Đảo gió ngang",
    "swing_v_toggle": "Đảo gió dọc (toggle)", "swing_h_toggle": "Đảo gió ngang (toggle)",
    "swing": "Đảo gió", "swing_toggle": "Đảo gió (toggle)",
    "turbo": "Turbo", "powerful": "Powerful",
    "econo": "Tiết kiệm", "quiet": "Yên tĩnh", "silent": "Im lặng",
    "sleep": "Chế độ ngủ", "light": "Đèn LED", "light_toggle": "Đèn LED (toggle)",
    "clean": "Tự vệ sinh", "mold": "Chống nấm mốc",
    "ion": "Ion lọc khí", "purify": "Lọc không khí",
    "health": "Sức khỏe", "filter": "Lọc bụi",
    "xfan": "Quạt X (sấy dàn)", "ifeel": "Cảm biến iFeel",
    "eye": "Cảm biến Eye", "eye_auto": "Eye tự động",
    "fresh_air": "Không khí tươi", "sensor": "Cảm biến",
    "sensor_temp": "Cảm biến nhiệt", "fahrenheit": "Đơn vị °F",
    "display": "Hiển thị", "display_temp": "Hiển thị nhiệt",
    "beep": "Tiếng bíp", "wifi": "WiFi",
    "timer": "Hẹn giờ", "timer_on": "Hẹn bật", "timer_off": "Hẹn tắt",
    "sleep_timer": "Hẹn giờ ngủ",
    "8cheat": "Sưởi 8°C giữ nhiệt", "10cheat": "Sưởi 10°C giữ nhiệt",
    "isee": "Cảm biến iSee", "isave_10c": "Tiết kiệm 10°C",
    "ecocool": "Eco Cool", "natural_flow": "Gió tự nhiên",
    "absense_detect": "Phát hiện vắng mặt",
    "direct_indirect": "Gió trực tiếp/gián tiếp",
    "weekly_timer": "Hẹn giờ tuần", "3d": "Chế độ 3D",
    "night": "Chế độ đêm", "max": "Công suất tối đa",
    "boost": "Tăng tốc", "lock": "Khóa điều khiển",
    "aux_heating": "Sưởi phụ",
    "breeze": "Gió nhẹ", "windfree": "WindFree",
    "super": "Siêu mạnh", "6th_sense": "Giác quan thứ 6",
    "outside_quiet": "Ngoài trời yên tĩnh",
    "follow": "Theo dõi", "hold": "Giữ",
    "ceiling": "Đèn trần", "wall": "Đèn tường",
    "humid": "Hút ẩm phụ", "save": "Tiết kiệm",
    "comfort": "Thoải mái", "airflow": "Luồng gió",
    "zone_follow": "Theo vùng",
    "half_degree": "Nửa độ 0.5°C",
    "dry_grade": "Mức hút ẩm",
    "supercool": "Siêu lạnh",
    "humidity": "Độ ẩm",
    "vane_left": "Cánh gió trái",
    "clean_toggle": "Tự vệ sinh (toggle)",
    "econo_toggle": "Tiết kiệm (toggle)",
    "swing_step_v": "Bước gió dọc",
    "swing_step_h": "Bước gió ngang",
    "power_button": "Nút nguồn",
    "model": "Model điều khiển",
}


class PresetBuilder:
    """Builder for a single protocol's JSON preset."""

    def __init__(self, protocol, ptype, brands, nbits, freq=38, repeat=0):
        self._p = {
            "protocol": protocol, "type": ptype,
            "nbits": nbits, "freq_khz": freq, "repeat": repeat,
            "brands": brands,
            "modes": {}, "fans": {}, "temp_range": {},
            "special_commands": {},
            "swing_v_positions": {}, "swing_h_positions": {},
            "features": {}, "commands": {},
        }
        self._modes = {}      # mode_name → value
        self._fans = {}        # fan_name → value
        self._temp_min = 16
        self._temp_max = 30
        self._auto_fan = "auto"
        self._mode_values = {}
        self._fan_values = {}

    # ── Features ───────────────────────────────────
    def add_bool(self, key, setter=None):
        self._p["features"][key] = {
            "label_vi": FEAT_VI.get(key, key),
            "type": "bool",
            "setter": setter or f"set{key.replace('_',' ').title().replace(' ','')}",
            "values": {"on": True, "off": False},
        }
        return self

    def add_enum(self, key, values, setter=None):
        """values: dict {name: numeric_value}"""
        self._p["features"][key] = {
            "label_vi": FEAT_VI.get(key, key),
            "type": "enum",
            "setter": setter or f"set{key.replace('_',' ').title().replace(' ','')}",
            "values": values,
        }
        return self

    def add_toggle_cmd(self, key, value, setter=None):
        """value: hex string or int for toggle command"""
        self._p["features"][key] = {
            "label_vi": FEAT_VI.get(key, key),
            "type": "toggle_command",
            "setter": setter or f"set{key.replace('_',' ').title().replace(' ','')}",
            "value": value if isinstance(value, str) else hex(value),
        }
        return self

    def add_range(self, key, min_val, max_val, unit="", setter=None):
        self._p["features"][key] = {
            "label_vi": FEAT_VI.get(key, key),
            "type": "range",
            "setter": setter or f"set{key.replace('_',' ').title().replace(' ','')}",
            "min": min_val, "max": max_val, "unit": unit,
        }
        return self

    # ── Swing positions ────────────────────────────
    def swing_v(self, key, value):
        self._p["swing_v_positions"][key] = {
            "value": value if isinstance(value, str) else (hex(value) if isinstance(value, int) and value > 15 else str(value)),
            "label_vi": f"Gió dọc: {SWING_V_VI.get(key, key)}",
        }
        return self

    def swing_h(self, key, value):
        self._p["swing_h_positions"][key] = {
            "value": value if isinstance(value, str) else (hex(value) if isinstance(value, int) and value > 15 else str(value)),
            "label_vi": f"Gió ngang: {SWING_H_VI.get(key, key)}",
        }
        return self

    # ── Special commands ───────────────────────────
    def special(self, key, label_vi, **kw):
        entry = {"label_vi": label_vi}
        entry.update(kw)
        self._p["special_commands"][key] = entry
        return self

    # ── Mode / Fan / Temp config ───────────────────
    def modes(self, mode_dict):
        """mode_dict: {name: numeric_value}"""
        self._modes = mode_dict
        self._p["modes"] = mode_dict
        return self

    def fans(self, fan_dict):
        self._fans = fan_dict
        self._p["fans"] = fan_dict
        return self

    def temp(self, tmin, tmax):
        self._temp_min = tmin
        self._temp_max = tmax
        self._p["temp_range"] = {"min": tmin, "max": tmax}
        return self

    # ── Command generation ─────────────────────────
    def _add_cmd(self, mode, tmp, fan, value_str=None, **extra):
        if tmp is not None:
            key = f"{mode}_{tmp}c_fan_{fan}"
            label = f"{MODE_VI.get(mode, mode)} {tmp}°C Gió {FAN_VI.get(fan, fan)}"
        else:
            key = f"{mode}_fan_{fan}"
            label = f"{MODE_VI.get(mode, mode)} Gió {FAN_VI.get(fan, fan)}"
        entry = {"label_vi": label, "mode": mode, "temp": tmp, "fan": fan,
                 "mode_value": self._modes.get(mode), "fan_value": self._fans.get(fan)}
        if value_str:
            entry["value"] = value_str
        entry.update(extra)
        self._p["commands"][key] = entry

    def gen_commands(self, auto_fan="auto", value_func=None):
        """Generate all mode/temp/fan combos.

        Mode categories:
          - MULTI_FAN (cool/heat + any unknown): all temps × all main fans
          - SINGLE_FAN (auto/dry): all temps × auto fan only
          - NO_TEMP (fan): no temp × all main fans
        """
        self._auto_fan = auto_fan
        main_fans = [f for f in self._fans
                     if f not in ("turbo", "econo", "silent", "powerful",
                                  "auto_cool", "auto_hot", "quiet")]
        # categorise
        SINGLE_FAN_MODES = {"auto", "dry"}
        NO_TEMP_MODES = {"fan"}
        for mode, _val in self._modes.items():
            if mode == "off":
                continue
            if mode in NO_TEMP_MODES:
                for fan in main_fans:
                    v = value_func(mode, None, fan) if value_func else None
                    self._add_cmd(mode, None, fan, v)
            elif mode in SINGLE_FAN_MODES:
                af = auto_fan if auto_fan in self._fans else list(self._fans.keys())[0]
                for t in range(self._temp_min, self._temp_max + 1):
                    v = value_func(mode, t, af) if value_func else None
                    self._add_cmd(mode, t, af, v)
            else:
                # MULTI_FAN: cool, heat, recycle, smart, dehumidify, ventilate, sleep_mode, etc.
                for t in range(self._temp_min, self._temp_max + 1):
                    for fan in main_fans:
                        v = value_func(mode, t, fan) if value_func else None
                        self._add_cmd(mode, t, fan, v)
        return self

    # ── Build & Save ───────────────────────────────
    def build(self):
        return self._p

    def save(self, filename, output_dir="preset_data/ac_presets"):
        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, f"{filename}_full_preset.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self._p, f, ensure_ascii=False, indent=2)
        return path


# ── Utility for value-based protocols ──────────
def reverse_bits(value, nbits):
    result = 0
    for _ in range(nbits):
        result = (result << 1) | (value & 1)
        value >>= 1
    return result

def invert_bits(data, nbits):
    return (~data) & ((1 << nbits) - 1)
