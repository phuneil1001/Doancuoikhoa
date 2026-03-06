"""Panasonic family generators — panasonic_ac (216-bit) and panasonic_ac32."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def gen_panasonic_ac():
    b = PresetBuilder("PANASONIC_AC", "state", ["Panasonic","National"], 216)
    b.modes({"auto":0,"dry":2,"cool":3,"heat":4,"fan":6})
    b.fans({"min":0,"low":1,"med":2,"high":3,"max":4,"auto":7})
    b.temp(16, 30)
    b.add_bool("power","setPower"); b.add_bool("quiet","setQuiet")
    b.add_bool("powerful","setPowerful"); b.add_bool("ion","setIon")
    b.add_enum("swing_v",{
        "highest":1,"high":2,"middle":3,"low":4,"lowest":5,"auto":0xF
    },"setSwingVertical")
    b.add_enum("swing_h",{
        "middle":6,"full_left":9,"left":10,"right":11,"full_right":12,"auto":13
    },"setSwingHorizontal")
    b.add_range("timer_on",0,1439,"minutes","setOnTimer")
    b.add_range("timer_off",0,1439,"minutes","setOffTimer")
    for k,v in [("highest",1),("high",2),("middle",3),("low",4),("lowest",5),("auto",0xF)]:
        b.swing_v(k,v)
    for k,v in [("middle",6),("full_left",9),("left",10),("right",11),("full_right",12),("auto",13)]:
        b.swing_h(k,v)
    b.gen_commands(); b.save("panasonic_ac")

def gen_panasonic_ac32():
    b = PresetBuilder("PANASONIC_AC32", "state", ["Panasonic"], 32)
    b.modes({"fan":1,"cool":2,"dry":3,"heat":4,"auto":6})
    b.fans({"min":2,"low":3,"med":4,"high":5,"max":6,"auto":0xF})
    b.temp(16, 30)
    b.add_bool("power_toggle","setPowerToggle")
    b.add_enum("swing_v",{"auto":7},"setSwingVertical")
    b.add_bool("swing_h","setSwingHorizontal")
    b.swing_v("auto",7)
    b.gen_commands(); b.save("panasonic_ac32")

def generate():
    gen_panasonic_ac(); gen_panasonic_ac32()

if __name__ == "__main__":
    generate()
