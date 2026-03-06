"""Samsung AC generator — state-based, 168-bit."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def generate():
    b = PresetBuilder("SAMSUNG_AC", "state", ["Samsung"], 168)
    b.modes({"auto": 0, "cool": 1, "dry": 2, "fan": 3, "heat": 4})
    b.fans({"auto": 0, "low": 2, "med": 4, "high": 5, "auto2": 6, "turbo": 7})
    b.temp(16, 30)
    # Features
    b.add_bool("power", "setPower")
    b.add_bool("display", "setDisplay")
    b.add_bool("clean", "setClean")
    b.add_bool("ion", "setIon")
    b.add_bool("beep", "setBeep")
    b.add_bool("quiet", "setQuiet")
    b.add_bool("sleep", "setSleep")
    b.add_bool("powerful", "setPowerful")
    b.add_bool("breeze", "setBreeze")
    b.add_bool("econo", "setEcono")
    b.add_enum("swing", {
        "v_only": 2, "h_only": 3, "both": 4, "off": 7
    }, "setSwing")
    b.add_bool("swing_v", "setSwing")
    b.add_bool("swing_h", "setSwingH")
    b.add_range("timer_on", 0, 1440, "minutes", "setOnTimer")
    b.add_range("timer_off", 0, 1440, "minutes", "setOffTimer")
    b.add_range("sleep_timer", 0, 1440, "minutes", "setSleepTimer")
    # Swing positions
    b.swing_v("auto", 2); b.swing_v("off", 7)
    b.swing_h("auto", 3); b.swing_h("off", 7)
    # Specials
    b.special("powerful_on", "Powerful bật", fan_special=3)
    b.special("breeze_on", "Breeze/WindFree bật", fan_special=5)
    b.special("econo_on", "Tiết kiệm bật", fan_special=7)
    b.special("fan_special_off", "Tắt chế độ quạt đặc biệt", fan_special=0)
    b.gen_commands()
    b.save("samsung_ac")

if __name__ == "__main__":
    generate()
