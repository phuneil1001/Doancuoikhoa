"""Electra AC generator — state-based, 104-bit."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def generate():
    b = PresetBuilder("ELECTRA_AC", "state", ["Electra", "AUX"], 104)
    b.modes({"auto":0,"cool":1,"dry":2,"heat":4,"fan":6})
    b.fans({"auto":5,"low":3,"med":2,"high":1})
    b.temp(16, 32)
    b.add_bool("power","setPower")
    b.add_bool("clean","setClean")
    b.add_bool("turbo","setTurbo")
    b.add_bool("quiet","setQuiet")
    b.add_bool("ifeel","setIFeel")
    b.add_bool("sensor","setSensorUpdate")
    b.add_enum("swing_v",{"on":0,"off":7},"setSwingV")
    b.add_enum("swing_h",{"on":0,"off":7},"setSwingH")
    b.add_enum("light_toggle",{
        "on":0x15,"off":0x08
    },"setLightToggle")
    b.add_range("sensor_temp",0,50,"°C","setSensorTemp")
    b.swing_v("on",0); b.swing_v("off",7)
    b.swing_h("on",0); b.swing_h("off",7)
    b.gen_commands(); b.save("electra_ac")

if __name__ == "__main__":
    generate()
