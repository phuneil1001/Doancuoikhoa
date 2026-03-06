# -*- coding: utf-8 -*-
"""Preset data for TV and Fan."""

# TV + Fan presets are separated from AC presets.

# ==================== DỮ LIỆU IR TV ====================

TV_BRANDS = {
    "Samsung": {
        "protocol": "SAMSUNG",
        "nbits": 32,
        "commands": {
            "power": {"value": "0xE0E040BF", "label_vi": "Nguồn"},
            "mute": {"value": "0xE0E0F00F", "label_vi": "Tắt tiếng"},
            "vol_up": {"value": "0xE0E0E01F", "label_vi": "Tăng âm"},
            "vol_down": {"value": "0xE0E0D02F", "label_vi": "Giảm âm"},
            "ch_up": {"value": "0xE0E048B7", "label_vi": "Kênh +"},
            "ch_down": {"value": "0xE0E008F7", "label_vi": "Kênh -"},
            "source": {"value": "0xE0E0807F", "label_vi": "Nguồn vào"},
            "menu": {"value": "0xE0E058A7", "label_vi": "Menu"},
            "home": {"value": "0xE0E09E61", "label_vi": "Home"},
            "back": {"value": "0xE0E01AE5", "label_vi": "Quay lại"},
            "up": {"value": "0xE0E006F9", "label_vi": "Lên"},
            "down": {"value": "0xE0E08679", "label_vi": "Xuống"},
            "left": {"value": "0xE0E0A659", "label_vi": "Trái"},
            "right": {"value": "0xE0E046B9", "label_vi": "Phải"},
            "ok": {"value": "0xE0E016E9", "label_vi": "OK"},
            "num_0": {"value": "0xE0E08877", "label_vi": "0"},
            "num_1": {"value": "0xE0E020DF", "label_vi": "1"},
            "num_2": {"value": "0xE0E0A05F", "label_vi": "2"},
            "num_3": {"value": "0xE0E0609F", "label_vi": "3"},
            "num_4": {"value": "0xE0E010EF", "label_vi": "4"},
            "num_5": {"value": "0xE0E0906F", "label_vi": "5"},
            "num_6": {"value": "0xE0E050AF", "label_vi": "6"},
            "num_7": {"value": "0xE0E030CF", "label_vi": "7"},
            "num_8": {"value": "0xE0E0B04F", "label_vi": "8"},
            "num_9": {"value": "0xE0E0708F", "label_vi": "9"},
        },
    },
    "LG": {
        "protocol": "NEC",
        "nbits": 32,
        "commands": {
            "power": {"value": "0x20DF10EF", "label_vi": "Nguồn"},
            "mute": {"value": "0x20DF906F", "label_vi": "Tắt tiếng"},
            "vol_up": {"value": "0x20DF40BF", "label_vi": "Tăng âm"},
            "vol_down": {"value": "0x20DFC03F", "label_vi": "Giảm âm"},
            "ch_up": {"value": "0x20DF00FF", "label_vi": "Kênh +"},
            "ch_down": {"value": "0x20DF807F", "label_vi": "Kênh -"},
            "source": {"value": "0x20DFD02F", "label_vi": "Nguồn vào"},
            "menu": {"value": "0x20DFC23D", "label_vi": "Menu"},
            "home": {"value": "0x20DF3AC5", "label_vi": "Home"},
            "back": {"value": "0x20DF14EB", "label_vi": "Quay lại"},
            "up": {"value": "0x20DF02FD", "label_vi": "Lên"},
            "down": {"value": "0x20DF827D", "label_vi": "Xuống"},
            "left": {"value": "0x20DFE01F", "label_vi": "Trái"},
            "right": {"value": "0x20DF609F", "label_vi": "Phải"},
            "ok": {"value": "0x20DF22DD", "label_vi": "OK"},
            "num_0": {"value": "0x20DF08F7", "label_vi": "0"},
            "num_1": {"value": "0x20DF8877", "label_vi": "1"},
            "num_2": {"value": "0x20DF48B7", "label_vi": "2"},
            "num_3": {"value": "0x20DFC837", "label_vi": "3"},
            "num_4": {"value": "0x20DF28D7", "label_vi": "4"},
            "num_5": {"value": "0x20DFA857", "label_vi": "5"},
            "num_6": {"value": "0x20DF6897", "label_vi": "6"},
            "num_7": {"value": "0x20DFE817", "label_vi": "7"},
            "num_8": {"value": "0x20DF18E7", "label_vi": "8"},
            "num_9": {"value": "0x20DF9867", "label_vi": "9"},
        },
    },
    "Sony": {
        "protocol": "SONY",
        "nbits": 12,
        "commands": {
            "power": {"value": "0xA90", "label_vi": "Nguồn"},
            "mute": {"value": "0x290", "label_vi": "Tắt tiếng"},
            "vol_up": {"value": "0x490", "label_vi": "Tăng âm"},
            "vol_down": {"value": "0xC90", "label_vi": "Giảm âm"},
            "ch_up": {"value": "0x090", "label_vi": "Kênh +"},
            "ch_down": {"value": "0x890", "label_vi": "Kênh -"},
            "source": {"value": "0xA50", "label_vi": "Nguồn vào"},
            "menu": {"value": "0x070", "label_vi": "Menu"},
            "home": {"value": "0x070", "label_vi": "Home"},
            "back": {"value": "0xC70", "label_vi": "Quay lại"},
            "up": {"value": "0x2F0", "label_vi": "Lên"},
            "down": {"value": "0xAF0", "label_vi": "Xuống"},
            "left": {"value": "0x2D0", "label_vi": "Trái"},
            "right": {"value": "0xCD0", "label_vi": "Phải"},
            "ok": {"value": "0xA70", "label_vi": "OK"},
            "num_0": {"value": "0x910", "label_vi": "0"},
            "num_1": {"value": "0x010", "label_vi": "1"},
            "num_2": {"value": "0x810", "label_vi": "2"},
            "num_3": {"value": "0x410", "label_vi": "3"},
            "num_4": {"value": "0xC10", "label_vi": "4"},
            "num_5": {"value": "0x210", "label_vi": "5"},
            "num_6": {"value": "0xA10", "label_vi": "6"},
            "num_7": {"value": "0x610", "label_vi": "7"},
            "num_8": {"value": "0xE10", "label_vi": "8"},
            "num_9": {"value": "0x110", "label_vi": "9"},
        },
    },
    "Panasonic": {
        "protocol": "PANASONIC",
        "nbits": 48,
        "address": "0x4004",
        "commands": {
            "power": {"value": "0x100BCBD", "label_vi": "Nguồn"},
            "mute": {"value": "0x100BCBD", "label_vi": "Tắt tiếng"},
            "vol_up": {"value": "0x100401", "label_vi": "Tăng âm"},
            "vol_down": {"value": "0x100C01", "label_vi": "Giảm âm"},
            "ch_up": {"value": "0x100200", "label_vi": "Kênh +"},
            "ch_down": {"value": "0x100A00", "label_vi": "Kênh -"},
            "source": {"value": "0x100A0A1", "label_vi": "Nguồn vào"},
            "menu": {"value": "0x100D0D1", "label_vi": "Menu"},
            "home": {"value": "0x1004949", "label_vi": "Home"},
            "back": {"value": "0x1002B2B", "label_vi": "Quay lại"},
            "up": {"value": "0x1005253", "label_vi": "Lên"},
            "down": {"value": "0x100D2D3", "label_vi": "Xuống"},
            "left": {"value": "0x1007273", "label_vi": "Trái"},
            "right": {"value": "0x100F2F3", "label_vi": "Phải"},
            "ok": {"value": "0x1009293", "label_vi": "OK"},
            "num_0": {"value": "0x1000809", "label_vi": "0"},
            "num_1": {"value": "0x1000001", "label_vi": "1"},
            "num_2": {"value": "0x1008081", "label_vi": "2"},
            "num_3": {"value": "0x1004041", "label_vi": "3"},
            "num_4": {"value": "0x100C0C1", "label_vi": "4"},
            "num_5": {"value": "0x1002021", "label_vi": "5"},
            "num_6": {"value": "0x100A0A1", "label_vi": "6"},
            "num_7": {"value": "0x1006061", "label_vi": "7"},
            "num_8": {"value": "0x100E0E1", "label_vi": "8"},
            "num_9": {"value": "0x1001011", "label_vi": "9"},
        },
    },
    "Sharp": {
        "protocol": "SHARP",
        "nbits": 15,
        "commands": {
            "power": {"value": "0x41A2", "label_vi": "Nguồn"},
            "mute": {"value": "0x41A3", "label_vi": "Tắt tiếng"},
            "vol_up": {"value": "0x41A4", "label_vi": "Tăng âm"},
            "vol_down": {"value": "0x41A5", "label_vi": "Giảm âm"},
            "ch_up": {"value": "0x41A6", "label_vi": "Kênh +"},
            "ch_down": {"value": "0x41A7", "label_vi": "Kênh -"},
            "source": {"value": "0x41A8", "label_vi": "Nguồn vào"},
            "menu": {"value": "0x41B5", "label_vi": "Menu"},
            "up": {"value": "0x41B6", "label_vi": "Lên"},
            "down": {"value": "0x41B7", "label_vi": "Xuống"},
            "left": {"value": "0x41B8", "label_vi": "Trái"},
            "right": {"value": "0x41B9", "label_vi": "Phải"},
            "ok": {"value": "0x41BA", "label_vi": "OK"},
        },
    },
    "Toshiba": {
        "protocol": "NEC",
        "nbits": 32,
        "commands": {
            "power": {"value": "0x02FD48B7", "label_vi": "Nguồn"},
            "mute": {"value": "0x02FD08F7", "label_vi": "Tắt tiếng"},
            "vol_up": {"value": "0x02FD58A7", "label_vi": "Tăng âm"},
            "vol_down": {"value": "0x02FD7887", "label_vi": "Giảm âm"},
            "ch_up": {"value": "0x02FDD827", "label_vi": "Kênh +"},
            "ch_down": {"value": "0x02FDF807", "label_vi": "Kênh -"},
            "source": {"value": "0x02FDF00F", "label_vi": "Nguồn vào"},
            "menu": {"value": "0x02FDC43B", "label_vi": "Menu"},
            "up": {"value": "0x02FD41BE", "label_vi": "Lên"},
            "down": {"value": "0x02FDC13E", "label_vi": "Xuống"},
            "left": {"value": "0x02FD01FE", "label_vi": "Trái"},
            "right": {"value": "0x02FD817E", "label_vi": "Phải"},
            "ok": {"value": "0x02FD44BB", "label_vi": "OK"},
        },
    },
    "TCL": {
        "protocol": "NEC",
        "nbits": 32,
        "commands": {
            "power": {"value": "0x40BF12ED", "label_vi": "Nguồn"},
            "mute": {"value": "0x40BF926D", "label_vi": "Tắt tiếng"},
            "vol_up": {"value": "0x40BF42BD", "label_vi": "Tăng âm"},
            "vol_down": {"value": "0x40BFC23D", "label_vi": "Giảm âm"},
            "ch_up": {"value": "0x40BF02FD", "label_vi": "Kênh +"},
            "ch_down": {"value": "0x40BF827D", "label_vi": "Kênh -"},
            "source": {"value": "0x40BF807F", "label_vi": "Nguồn vào"},
            "menu": {"value": "0x40BF9867", "label_vi": "Menu"},
            "home": {"value": "0x40BFE21D", "label_vi": "Home"},
            "back": {"value": "0x40BF22DD", "label_vi": "Quay lại"},
            "up": {"value": "0x40BF18E7", "label_vi": "Lên"},
            "down": {"value": "0x40BF58A7", "label_vi": "Xuống"},
            "left": {"value": "0x40BFD827", "label_vi": "Trái"},
            "right": {"value": "0x40BF38C7", "label_vi": "Phải"},
            "ok": {"value": "0x40BF7887", "label_vi": "OK"},
        },
    },
    "Philips": {
        "protocol": "RC6",
        "nbits": 20,
        "commands": {
            "power": {"value": "0x0C", "label_vi": "Nguồn"},
            "mute": {"value": "0x0D", "label_vi": "Tắt tiếng"},
            "vol_up": {"value": "0x10", "label_vi": "Tăng âm"},
            "vol_down": {"value": "0x11", "label_vi": "Giảm âm"},
            "ch_up": {"value": "0x20", "label_vi": "Kênh +"},
            "ch_down": {"value": "0x21", "label_vi": "Kênh -"},
            "source": {"value": "0x38", "label_vi": "Nguồn vào"},
            "menu": {"value": "0x54", "label_vi": "Menu"},
            "up": {"value": "0x58", "label_vi": "Lên"},
            "down": {"value": "0x59", "label_vi": "Xuống"},
            "left": {"value": "0x5A", "label_vi": "Trái"},
            "right": {"value": "0x5B", "label_vi": "Phải"},
            "ok": {"value": "0x5C", "label_vi": "OK"},
        },
    },
}

# ==================== DỮ LIỆU IR QUẠT ====================

FAN_BRANDS = {
    "Generic": {
        "protocol": "NEC",
        "nbits": 32,
        "commands": {
            "power": {"value": "0x00FF00FF", "label_vi": "Nguồn"},
            "speed_1": {"value": "0x00FF10EF", "label_vi": "Tốc độ 1"},
            "speed_2": {"value": "0x00FF20DF", "label_vi": "Tốc độ 2"},
            "speed_3": {"value": "0x00FF30CF", "label_vi": "Tốc độ 3"},
            "swing": {"value": "0x00FF40BF", "label_vi": "Đảo gió"},
            "timer": {"value": "0x00FF50AF", "label_vi": "Hẹn giờ"},
            "mode": {"value": "0x00FF60AF", "label_vi": "Chế độ"},
        },
    },
    "Panasonic": {
        "protocol": "PANASONIC",
        "nbits": 48,
        "address": "0x4004",
        "commands": {
            "power": {"value": "0x100BCBD", "label_vi": "Nguồn"},
            "speed_up": {"value": "0x100401", "label_vi": "Tăng tốc"},
            "speed_down": {"value": "0x100C01", "label_vi": "Giảm tốc"},
            "swing": {"value": "0x1009293", "label_vi": "Đảo gió"},
            "timer": {"value": "0x1004041", "label_vi": "Hẹn giờ"},
        },
    },
    "Mitsubishi": {
        "protocol": "MITSUBISHI",
        "nbits": 16,
        "commands": {
            "power": {"value": "0xE2E0", "label_vi": "Nguồn"},
            "speed_up": {"value": "0xE2F0", "label_vi": "Tăng tốc"},
            "speed_down": {"value": "0xE2D0", "label_vi": "Giảm tốc"},
            "swing": {"value": "0xE2C0", "label_vi": "Đảo gió"},
        },
    },
}


def get_auto_tv_protocol_map(path=None):
    """Return auto-extracted TV protocol map; empty dict if unavailable."""
    try:
        from .preset_data_tv_auto import load_tv_protocol_map
    except Exception:
        try:
            from preset_data_tv_auto import load_tv_protocol_map
        except Exception:
            return {}
    return load_tv_protocol_map(path=path)


def get_tv_brands_merged(protocol_mode="strict", map_path=None):
    """
    Merge manual TV presets with auto-generated learning-first presets.

    Manual presets in TV_BRANDS are kept as-is.
    Auto presets are appended only for brands not already in TV_BRANDS.
    """
    try:
        from .preset_data_tv_auto import merge_manual_with_auto
    except Exception:
        try:
            from preset_data_tv_auto import merge_manual_with_auto
        except Exception:
            return dict(TV_BRANDS)
    return merge_manual_with_auto(
        TV_BRANDS,
        path=map_path,
        protocol_mode=protocol_mode,
    )
