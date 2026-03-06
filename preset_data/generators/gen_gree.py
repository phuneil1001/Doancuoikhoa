"""Gree AC generator — state-based, 64-bit."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def generate():
    b = PresetBuilder("GREE", "state", ["Gree", "TOSOT", "Yonan", "Green"], 64)
    b.modes({"cool": 1, "heat": 4, "dry": 2, "fan": 3, "auto": 0})
    b.fans({"auto": 0, "min": 1, "med": 2, "max": 3})
    b.temp(16, 30)
    # Features with full values
    b.add_bool("power", "setPower")
    b.add_bool("sleep", "setSleep")
    b.add_bool("turbo", "setTurbo")
    b.add_bool("light", "setLight")
    b.add_bool("xfan", "setXFan")
    b.add_bool("ifeel", "setIFeel")
    b.add_bool("wifi", "setWiFi")
    b.add_bool("econo", "setEcono")
    b.add_bool("fahrenheit", "setUseFahrenheit")
    b.add_enum("display_temp", {"off": 0, "set": 1, "inside": 2, "outside": 3}, "setDisplayTempSource")
    b.add_range("timer", 0, 1440, "minutes", "setTimer")
    b.add_enum("swing_v", {
        "last_pos": 0, "auto": 1, "up": 2, "middle_up": 3,
        "middle": 4, "middle_down": 5, "down": 6,
        "down_auto": 7, "middle_auto": 9, "up_auto": 11
    }, "setSwingVertical")
    b.add_enum("swing_h", {
        "off": 0, "auto": 1, "left_max": 2, "left": 3,
        "middle": 4, "right": 5, "right_max": 6
    }, "setSwingHorizontal")
    # Swing positions
    for k, v in [("last_pos",0),("auto",1),("up",2),("middle_up",3),("middle",4),
                 ("middle_down",5),("down",6),("down_auto",7),("middle_auto",9),("up_auto",11)]:
        b.swing_v(k, v)
    for k, v in [("off",0),("auto",1),("left_max",2),("left",3),("middle",4),("right",5),("right_max",6)]:
        b.swing_h(k, v)
    # Specials
    b.special("econo_mode", "Chế độ tiết kiệm (mode=5)", mode_value=5)
    b.special("display_temp_off", "Tắt hiển thị nhiệt", display_temp=0)
    b.special("display_temp_set", "Hiển thị nhiệt đặt", display_temp=1)
    b.special("display_temp_inside", "Hiển thị nhiệt trong", display_temp=2)
    b.special("display_temp_outside", "Hiển thị nhiệt ngoài", display_temp=3)
    b.gen_commands()
    b.save("gree")

if __name__ == "__main__":
    generate()
