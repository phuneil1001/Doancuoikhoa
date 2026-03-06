"""Kelvinator AC generator — state-based, 128-bit."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def generate():
    b = PresetBuilder("KELVINATOR", "state", ["Kelvinator","Electra Plus"], 128)
    b.modes({"auto":0,"cool":1,"dry":2,"fan":3,"heat":4})
    b.fans({"auto":0,"min":1,"low":2,"med":3,"high":4,"max":5})
    b.temp(16, 30)
    b.add_bool("power","setPower"); b.add_bool("quiet","setQuiet")
    b.add_bool("turbo","setTurbo"); b.add_bool("light","setLight")
    b.add_bool("ion","setIonFilter"); b.add_bool("xfan","setXFan")
    b.add_enum("swing_v",{
        "off":0,"auto":1,"highest":2,"upper_middle":3,"middle":4,
        "lower_middle":5,"lowest":6,"low_auto":7,"middle_auto":9,"high_auto":11
    },"setSwingVertical")
    b.add_bool("swing_h","setSwingHorizontal")
    for k,v in [("off",0),("auto",1),("highest",2),("upper_middle",3),("middle",4),
                ("lower_middle",5),("lowest",6),("low_auto",7),("middle_auto",9),("high_auto",11)]:
        b.swing_v(k,v)
    b.gen_commands(); b.save("kelvinator")

if __name__ == "__main__":
    generate()
