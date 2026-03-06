"""LG AC generator — value-based, 28-bit."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def _lg_checksum(val28):
    total = 0
    v = val28
    for _ in range(7):
        total += v & 0xF
        v >>= 4
    return total & 0xF

def _lg_value(mode, temp, fan):
    modes = {"cool":0,"dry":1,"fan":2,"auto":3,"heat":4}
    fans  = {"lowest":0,"low":1,"medium":2,"max":4,"auto":5}
    m = modes.get(mode,3); t = (temp-15) if temp else 15; f = fans.get(fan,5)
    raw = (0x88 << 20) | (m << 16) | (t << 12) | (f << 8)
    raw |= _lg_checksum(raw >> 4) & 0xF
    return hex(raw)

def generate():
    b = PresetBuilder("LG", "value", ["LG"], 28, repeat=0)
    b.modes({"cool":0,"dry":1,"fan":2,"auto":3,"heat":4})
    b.fans({"lowest":0,"low":1,"medium":2,"max":4,"auto":5})
    b.temp(16, 30)
    # Features — LG uses command-based toggles
    b.add_enum("power",{"on":0,"off":3},"setPower")
    b.add_toggle_cmd("light_toggle",0x88C00A6,"setLight")
    b.add_toggle_cmd("swing_v_toggle",0x8810001,"setSwingV")
    b.add_enum("swing_v",{
        "lowest":0x8813048,"low":0x8813059,"middle":0x881306A,
        "upper_middle":0x881307B,"high":0x881308C,"highest":0x881309D,
        "swing":0x8813149,"off":0x881315A
    },"setSwingV")
    b.add_enum("swing_h",{"auto":0x881316B,"off":0x881317C},"setSwingH")
    # Swing positions
    for k,v in [("lowest",0x8813048),("low",0x8813059),("middle",0x881306A),
                ("upper_middle",0x881307B),("high",0x881308C),("highest",0x881309D),
                ("swing",0x8813149),("off",0x881315A)]:
        b.swing_v(k,v)
    b.swing_h("auto",0x881316B); b.swing_h("off",0x881317C)
    # Specials
    b.special("power_off","Tắt nguồn",value="0x88C0051")
    b.special("light_toggle","Đèn LED (toggle)",value="0x88C00A6")
    b.special("swing_v_toggle","Đảo gió dọc (toggle)",value="0x8810001")
    b.gen_commands(value_func=_lg_value)
    b.save("lg")

if __name__ == "__main__":
    generate()
