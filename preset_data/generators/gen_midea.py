"""Midea AC generator — value-based, 48-bit."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder, reverse_bits

def _midea_checksum(data):
    s = 0
    for i in range(5):
        s += (data >> (8*i+8)) & 0xFF
    s = (256 - (s & 0xFF)) & 0xFF
    return (data & ~0xFF) | s

def _midea_value(mode, temp, fan):
    modes = {"cool":0,"dry":1,"auto":2,"heat":3,"fan":4}
    fans  = {"auto":0,"low":1,"med":2,"high":3}
    m = modes.get(mode,2); t = temp if temp else 25; f = fans.get(fan,0)
    b1 = 0xA2; b2 = (m << 5) | ((t - 16) & 0x1F); b3 = (f << 5)
    raw = (b1 << 40) | (b2 << 32) | (b3 << 24)
    raw = _midea_checksum(raw)
    return hex(raw)

def generate():
    b = PresetBuilder("MIDEA", "value", ["Midea","Comfee","Inventor","Kaysun"], 48)
    b.modes({"cool":0,"dry":1,"auto":2,"heat":3,"fan":4})
    b.fans({"auto":0,"low":1,"med":2,"high":3})
    b.temp(17, 30)
    # Features — Midea uses toggle commands (fixed 48-bit)
    b.add_bool("power","setPower")
    b.add_bool("sleep","setSleep")
    b.add_toggle_cmd("swing_v_toggle",0xA201FFFFFF7C,"setSwingVToggle")
    b.add_toggle_cmd("econo",0xA202FFFFFF7E,"setEconoToggle")
    b.add_toggle_cmd("light",0xA208FFFFFF75,"setLightToggle")
    b.add_toggle_cmd("turbo",0xA209FFFFFF74,"setTurboToggle")
    b.add_toggle_cmd("clean",0xA20DFFFFFF70,"setCleanToggle")
    b.add_toggle_cmd("8cheat",0xA20FFFFFFF73,"set8CHeatToggle")
    b.add_enum("quiet",{"on":0xA212FFFFFF6E,"off":0xA213FFFFFF6F},"setQuiet")
    b.add_range("sensor_temp",0,30,"°C","setSensorTemp")
    b.add_bool("fahrenheit","setUseFahrenheit")
    b.add_bool("beep_disable","setEnableBeep")
    # Specials
    b.special("swing_v_toggle","Đảo gió dọc (toggle)",value="0xA201FFFFFF7C")
    b.special("econo_toggle","Tiết kiệm (toggle)",value="0xA202FFFFFF7E")
    b.special("light_toggle","LED (toggle)",value="0xA208FFFFFF75")
    b.special("turbo_toggle","Turbo (toggle)",value="0xA209FFFFFF74")
    b.special("clean_toggle","Tự vệ sinh (toggle)",value="0xA20DFFFFFF70")
    b.special("8cheat_toggle","Sưởi 8°C (toggle)",value="0xA20FFFFFFF73")
    b.special("quiet_on","Yên tĩnh bật",value="0xA212FFFFFF6E")
    b.special("quiet_off","Yên tĩnh tắt",value="0xA213FFFFFF6F")
    b.gen_commands(value_func=_midea_value)
    b.save("midea")

if __name__ == "__main__":
    generate()
