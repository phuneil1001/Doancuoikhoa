# -*- coding: utf-8 -*-
"""
Script seed dữ liệu IR thực tế cho TV và Điều hòa vào database.
Dữ liệu được tham khảo từ thư viện IRremoteESP8266 và các nguồn công khai.
"""

import sqlite3
import json
import os
import sys

DB_PATH = os.getenv("DB_PATH", "smartir.db")
ENABLE_AUTO_TV_MAP = os.getenv("ENABLE_AUTO_TV_MAP", "0") == "1"
AUTO_TV_PROTOCOL_MODE = os.getenv("AUTO_TV_PROTOCOL_MODE", "all")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def get_connection():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def _table_columns(cur, table_name):
    cur.execute(f"PRAGMA table_info({table_name})")
    return {row[1] for row in cur.fetchall()}


def ensure_seed_schema(cur):
    """Ensure required tables/columns exist before seeding."""
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS presets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            brand TEXT,
            model TEXT,
            display_name TEXT,
            layout_version TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS preset_commands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            preset_id INTEGER NOT NULL,
            button_key TEXT NOT NULL,
            label_vi TEXT,
            ir_format TEXT NOT NULL,
            protocol TEXT,
            nbits INTEGER,
            address INTEGER,
            command INTEGER,
            value INTEGER,
            raw_data_json TEXT,
            state_hex TEXT,
            freq_khz INTEGER,
            repeat INTEGER,
            mode TEXT,
            temp INTEGER,
            fan TEXT,
            extra_json TEXT,
            UNIQUE(preset_id, button_key)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS button_templates (
            type TEXT NOT NULL,
            button_key TEXT NOT NULL,
            label_vi TEXT,
            grp TEXT,
            order_index INTEGER,
            PRIMARY KEY (type, button_key)
        )
        """
    )

    preset_cols = _table_columns(cur, "presets")
    if "layout_version" not in preset_cols:
        cur.execute("ALTER TABLE presets ADD COLUMN layout_version TEXT")

    preset_command_cols = _table_columns(cur, "preset_commands")
    command_migrations = [
        ("raw_data_json", "TEXT"),
        ("state_hex", "TEXT"),
        ("freq_khz", "INTEGER"),
        ("repeat", "INTEGER"),
        ("mode", "TEXT"),
        ("temp", "INTEGER"),
        ("fan", "TEXT"),
        ("extra_json", "TEXT"),
    ]
    for col_name, col_type in command_migrations:
        if col_name not in preset_command_cols:
            cur.execute(f"ALTER TABLE preset_commands ADD COLUMN {col_name} {col_type}")

    template_cols = _table_columns(cur, "button_templates")
    if "grp" not in template_cols:
        cur.execute("ALTER TABLE button_templates ADD COLUMN grp TEXT")
    if "order_index" not in template_cols:
        cur.execute("ALTER TABLE button_templates ADD COLUMN order_index INTEGER")



from preset_data_ac import AC_BRANDS
from preset_data_ac_fullstate import AC_FULLSTATE_PRESETS
from preset_data_fan_tv import TV_BRANDS, FAN_BRANDS, get_tv_brands_merged


def get_effective_tv_brands():
    """Return manual TV brands or merged auto-map TV brands based on env flag."""
    if not ENABLE_AUTO_TV_MAP:
        return TV_BRANDS
    try:
        merged = get_tv_brands_merged(protocol_mode=AUTO_TV_PROTOCOL_MODE)
        if isinstance(merged, dict) and merged:
            print(
                f"Auto TV map enabled: {len(TV_BRANDS)} -> {len(merged)} brands "
                f"(mode={AUTO_TV_PROTOCOL_MODE})"
            )
            return merged
    except Exception as exc:
        print(f"WARNING: auto TV map unavailable, fallback to manual TV_BRANDS: {exc}")
    return TV_BRANDS

def clear_presets(cur):
    """Xóa tất cả preset cũ"""
    cur.execute("DELETE FROM preset_commands")
    cur.execute("DELETE FROM presets")
    print("Đã xóa preset cũ")


def seed_tv_presets(cur):
    """Seed dữ liệu TV vào database"""
    print("\n=== Seeding TV Presets ===")
    
    for brand, data in get_effective_tv_brands().items():
        model = f"TV-{brand.lower().replace(' ', '')}"
        display_name = f"{brand} TV"
        
        cur.execute(
            """
            INSERT INTO presets(type, brand, model, display_name, layout_version)
            VALUES(?,?,?,?,?)
            """,
            ("tv", brand, model, display_name, "v2"),
        )
        preset_id = cur.lastrowid
        print(f"  + {display_name} (preset_id={preset_id})")
        
        protocol = data["protocol"]
        nbits = data.get("nbits", 32)
        address = data.get("address")
        
        for cmd_key, cmd_data in data["commands"].items():
            value = cmd_data["value"]
            label_vi = cmd_data["label_vi"]
            
            cur.execute(
                """
                INSERT INTO preset_commands(
                    preset_id, button_key, label_vi, ir_format, protocol, nbits,
                    address, command, value, raw_data_json, state_hex, freq_khz, repeat
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    preset_id,
                    cmd_key,
                    label_vi,
                    "protocol",
                    protocol,
                    nbits,
                    int(address, 16) if address else None,
                    None,
                    value,
                    None,
                    None,
                    38,
                    0,
                ),
            )


def seed_ac_presets(cur):
    """Seed dữ liệu Điều hòa vào database"""
    print("\n=== Seeding AC Presets ===")
    
    for brand, data in AC_BRANDS.items():
        model = data.get("model", f"AC-{brand.lower().replace(' ', '')}")
        display_name = f"{brand} AC"
        
        cur.execute(
            """
            INSERT INTO presets(type, brand, model, display_name, layout_version)
            VALUES(?,?,?,?,?)
            """,
            ("ac", brand, model, display_name, "v2"),
        )
        preset_id = cur.lastrowid
        print(f"  + {display_name} (preset_id={preset_id})")
        
        protocol = data["protocol"]
        nbits = data.get("nbits")
        
        for cmd_key, cmd_data in data["commands"].items():
            label_vi = cmd_data["label_vi"]
            value = cmd_data.get("value")
            state_hex = cmd_data.get("state_hex")
            raw_data = cmd_data.get("raw_data")
            
            ir_format = "raw" if raw_data else "protocol"
            raw_json = json.dumps(raw_data) if raw_data else None
            
            cur.execute(
                """
                INSERT INTO preset_commands(
                    preset_id, button_key, label_vi, ir_format, protocol, nbits,
                    address, command, value, raw_data_json, state_hex, freq_khz, repeat
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    preset_id,
                    cmd_key,
                    label_vi,
                    ir_format,
                    protocol,
                    nbits,
                    None,
                    None,
                    value,
                    raw_json,
                    state_hex,
                    38,
                    0,
                ),
            )


def seed_ac_fullstate_presets(cur):
    """Seed du lieu full-state cho AC vao database"""
    print("\n=== Seeding AC Full-state Presets ===")

    for preset in AC_FULLSTATE_PRESETS:
        brand = preset.get("brand", "Coolix")
        model = preset.get("model", "AC-COOLIX-FULLSTATE")
        display_name = preset.get("display_name", f"{brand} AC Full state")
        layout_version = preset.get("layout_version", "full_state_v1")
        protocol = preset.get("protocol", "COOLIX")
        nbits = preset.get("nbits")
        freq_khz = preset.get("freq_khz", 38)
        repeat = preset.get("repeat", 1)

        cur.execute(
            """
            INSERT INTO presets(type, brand, model, display_name, layout_version)
            VALUES(?,?,?,?,?)
            """,
            ("ac", brand, model, display_name, layout_version),
        )
        preset_id = cur.lastrowid
        print(f"  + {display_name} (preset_id={preset_id})")

        for cmd_key, cmd_data in preset.get("commands", {}).items():
            label_vi = cmd_data.get("label_vi", cmd_key)
            value = cmd_data.get("value")
            state_hex = cmd_data.get("state_hex")
            raw_data = cmd_data.get("raw_data")

            ir_format = "raw" if raw_data else "protocol"
            raw_json = json.dumps(raw_data) if raw_data else None

            cur.execute(
                """
                INSERT INTO preset_commands(
                    preset_id, button_key, label_vi, ir_format, protocol, nbits,
                    address, command, value, raw_data_json, state_hex, freq_khz, repeat
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    preset_id,
                    cmd_key,
                    label_vi,
                    ir_format,
                    protocol,
                    nbits,
                    None,
                    None,
                    value,
                    raw_json,
                    state_hex,
                    freq_khz,
                    repeat,
                ),
            )


def seed_fan_presets(cur):
    """Seed dữ liệu Quạt vào database"""
    print("\n=== Seeding Fan Presets ===")
    
    for brand, data in FAN_BRANDS.items():
        model = f"FAN-{brand.lower().replace(' ', '')}"
        display_name = f"{brand} Fan"
        
        cur.execute(
            """
            INSERT INTO presets(type, brand, model, display_name, layout_version)
            VALUES(?,?,?,?,?)
            """,
            ("fan", brand, model, display_name, "v2"),
        )
        preset_id = cur.lastrowid
        print(f"  + {display_name} (preset_id={preset_id})")
        
        protocol = data["protocol"]
        nbits = data.get("nbits", 32)
        address = data.get("address")
        
        for cmd_key, cmd_data in data["commands"].items():
            value = cmd_data["value"]
            label_vi = cmd_data["label_vi"]
            
            cur.execute(
                """
                INSERT INTO preset_commands(
                    preset_id, button_key, label_vi, ir_format, protocol, nbits,
                    address, command, value, raw_data_json, state_hex, freq_khz, repeat
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    preset_id,
                    cmd_key,
                    label_vi,
                    "protocol",
                    protocol,
                    nbits,
                    int(address, 16) if address else None,
                    None,
                    value,
                    None,
                    None,
                    38,
                    0,
                ),
            )


def seed_button_templates(cur):
    """Seed mẫu nút theo loại thiết bị"""
    print("\n=== Seeding Button Templates ===")
    
    # Xóa template cũ
    cur.execute("DELETE FROM button_templates")
    
    templates = {
        "tv": [
            ("power", "Nguồn", "power", 1),
            ("source", "Nguồn vào", "power", 2),
            ("mute", "Tắt tiếng", "volume", 10),
            ("vol_up", "Tăng âm", "volume", 11),
            ("vol_down", "Giảm âm", "volume", 12),
            ("ch_up", "Kênh +", "channel", 20),
            ("ch_down", "Kênh -", "channel", 21),
            ("menu", "Menu", "navigation", 30),
            ("home", "Home", "navigation", 31),
            ("back", "Quay lại", "navigation", 32),
            ("up", "Lên", "navigation", 33),
            ("down", "Xuống", "navigation", 34),
            ("left", "Trái", "navigation", 35),
            ("right", "Phải", "navigation", 36),
            ("ok", "OK", "navigation", 37),
            ("num_0", "0", "numpad", 40),
            ("num_1", "1", "numpad", 41),
            ("num_2", "2", "numpad", 42),
            ("num_3", "3", "numpad", 43),
            ("num_4", "4", "numpad", 44),
            ("num_5", "5", "numpad", 45),
            ("num_6", "6", "numpad", 46),
            ("num_7", "7", "numpad", 47),
            ("num_8", "8", "numpad", 48),
            ("num_9", "9", "numpad", 49),
        ],
        "ac": [
            ("power_on", "Bật", "power", 1),
            ("power_off", "Tắt", "power", 2),
            ("temp_18", "18°C", "temperature", 10),
            ("temp_20", "20°C", "temperature", 11),
            ("temp_22", "22°C", "temperature", 12),
            ("temp_24", "24°C", "temperature", 13),
            ("temp_26", "26°C", "temperature", 14),
            ("temp_28", "28°C", "temperature", 15),
            ("mode_cool", "Làm lạnh", "mode", 20),
            ("mode_heat", "Sưởi ấm", "mode", 21),
            ("mode_dry", "Hút ẩm", "mode", 22),
            ("mode_fan", "Quạt", "mode", 23),
            ("mode_auto", "Tự động", "mode", 24),
            ("fan_auto", "Quạt tự động", "fan", 30),
            ("fan_low", "Gió nhẹ", "fan", 31),
            ("fan_med", "Gió vừa", "fan", 32),
            ("fan_high", "Gió mạnh", "fan", 33),
            ("swing", "Đảo gió", "swing", 40),
            ("swing_v", "Đảo dọc", "swing", 41),
            ("swing_h", "Đảo ngang", "swing", 42),
            ("timer_on", "Hẹn bật", "timer", 50),
            ("timer_off", "Hẹn tắt", "timer", 51),
        ],
        "fan": [
            ("power", "Nguồn", "power", 1),
            ("speed_1", "Tốc độ 1", "speed", 10),
            ("speed_2", "Tốc độ 2", "speed", 11),
            ("speed_3", "Tốc độ 3", "speed", 12),
            ("speed_up", "Tăng tốc", "speed", 13),
            ("speed_down", "Giảm tốc", "speed", 14),
            ("swing", "Đảo gió", "swing", 20),
            ("timer", "Hẹn giờ", "timer", 30),
            ("mode", "Chế độ", "mode", 40),
        ],
    }
    
    for typ, buttons in templates.items():
        for button_key, label_vi, grp, order_index in buttons:
            cur.execute(
                """
                INSERT INTO button_templates(type, button_key, label_vi, grp, order_index)
                VALUES(?,?,?,?,?)
                """,
                (typ, button_key, label_vi, grp, order_index),
            )
        print(f"  + {typ}: {len(buttons)} templates")


def main():
    print("=" * 50)
    print("SEED IR DATA FOR SMART IR HUB")
    print("=" * 50)
    
    con = get_connection()
    cur = con.cursor()
    ensure_seed_schema(cur)
    
    # Xóa preset cũ (giữ lại preset do người dùng tạo)
    clear_presets(cur)
    
    # Seed dữ liệu mới
    seed_tv_presets(cur)
    seed_ac_presets(cur)
    seed_ac_fullstate_presets(cur)
    seed_fan_presets(cur)
    seed_button_templates(cur)
    
    con.commit()
    
    # Thống kê
    print("\n" + "=" * 50)
    print("THỐNG KÊ")
    print("=" * 50)
    
    stats = cur.execute(
        """
        SELECT type, COUNT(*) as count FROM presets GROUP BY type
        """
    ).fetchall()
    for row in stats:
        print(f"  {row['type']}: {row['count']} presets")
    
    total_cmds = cur.execute("SELECT COUNT(*) FROM preset_commands").fetchone()[0]
    print(f"  Tổng số commands: {total_cmds}")
    
    con.close()
    print("\n✅ Seed hoàn tất!")


if __name__ == "__main__":
    main()
