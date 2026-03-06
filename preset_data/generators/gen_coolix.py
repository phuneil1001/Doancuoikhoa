"""Coolix AC generator — value-based, 24-bit."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder, reverse_bits, invert_bits

_TEMP_MAP = {17:0,18:1,19:3,20:2,21:6,22:7,23:5,24:4,25:12,26:13,27:9,28:8,29:10,30:11}
_MODES = {"cool":0,"dry":1,"auto":2,"heat":3}
_FANS = {"auto0":0,"max":1,"med":2,"min":4,"auto":5}
_FAN_TEMP_CODE = 0b1110

def _coolix_value(mode, temp, fan):
    if mode == "fan":
        t_code = _FAN_TEMP_CODE
        m_code = _MODES["auto"]
        f_code = _FANS.get(fan, _FANS["auto"])
    else:
        m_code = _MODES.get(mode, 2)
        t_code = _TEMP_MAP.get(temp, 0)
        f_code = _FANS.get(fan, _FANS["auto"])
    b1 = 0xB2
    raw2 = (m_code << 2) | ((t_code >> 2) & 0x03)
    b2 = (raw2 & 0x0F) | ((raw2 & 0x0F) << 4)  # simplified
    b2 = ((m_code & 0x03) << 2) | ((t_code >> 2) & 0x03)
    b2 = b2 & 0x0F
    b2_full = (b2 << 4) | (invert_bits(b2, 4))
    raw3 = ((t_code & 0x03) << 5) | ((f_code & 0x07) << 2)
    b3 = raw3 & 0xFF
    val = (b1 << 16) | (b2_full << 8) | b3
    return hex(val)

def generate():
    b = PresetBuilder("COOLIX", "value", ["Casper","Beko","Midea(Coolix)","TCL(Coolix)"], 24)
    b.modes({"cool":0,"dry":1,"auto":2,"heat":3,"fan":4})
    b.fans({"auto":5,"auto0":0,"max":1,"med":2,"min":4})
    b.temp(17, 30)
    # Features — Coolix uses toggle commands (stateless)
    b.add_bool("power","setPower")
    b.add_toggle_cmd("swing_v_toggle",0xB26BE0,"setSwing")
    b.add_toggle_cmd("sleep",0xB2E003,"setSleep")
    b.add_toggle_cmd("turbo",0xB5F5A2,"setTurbo")
    b.add_toggle_cmd("light",0xB5F5A5,"setLed")
    b.add_toggle_cmd("clean",0xB5F5AA,"setClean")
    b.add_bool("zone_follow","setZoneFollow")
    b.add_range("sensor_temp",0,30,"°C","setSensorTemp")
    # Special commands
    b.special("power_off","Tắt nguồn",value="0xB27BE0")
    b.special("swing_toggle","Đảo gió (toggle)",value="0xB26BE0")
    b.special("sleep_toggle","Ngủ (toggle)",value="0xB2E003")
    b.special("turbo_toggle","Turbo (toggle)",value="0xB5F5A2")
    b.special("led_toggle","LED (toggle)",value="0xB5F5A5")
    b.special("clean_toggle","Tự vệ sinh (toggle)",value="0xB5F5AA")
    b.special("fan_mode","Chế độ quạt",value="0xB2BFE4")
    b.gen_commands(value_func=_coolix_value)
    b.save("coolix")

if __name__ == "__main__":
    generate()
