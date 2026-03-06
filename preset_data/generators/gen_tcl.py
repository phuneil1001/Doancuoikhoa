"""TCL family generators — tcl112ac, teknopoint."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def gen_tcl112ac():
    b = PresetBuilder("TCL112AC", "state", ["TCL","Teknopoint(TCL)"], 112)
    b.modes({"heat":1,"dry":2,"cool":3,"fan":7,"auto":8})
    b.fans({"auto":0,"quiet":1,"low":2,"med":3,"high":5})
    b.temp(16, 31)
    b.add_bool("power","setPower"); b.add_bool("turbo","setTurbo")
    b.add_bool("quiet","setQuiet"); b.add_bool("econo","setEcono")
    b.add_bool("health","setHealth"); b.add_bool("light","setLight")
    b.add_bool("half_degree","setHalfDegree")
    b.add_enum("swing_v",{
        "off":0,"highest":1,"high":2,"middle":3,"low":4,"lowest":5,"auto":7
    },"setSwingVertical")
    b.add_bool("swing_h","setSwingHorizontal")
    b.add_range("timer_on",0,1440,"minutes","setOnTimer")
    b.add_range("timer_off",0,1440,"minutes","setOffTimer")
    for k,v in [("off",0),("highest",1),("high",2),("middle",3),("low",4),("lowest",5),("auto",7)]:
        b.swing_v(k,v)
    b.gen_commands(); b.save("tcl112ac")

def gen_teknopoint():
    """Teknopoint uses TCL112AC class (model GZ055BE1)."""
    b = PresetBuilder("TEKNOPOINT", "state", ["Teknopoint"], 112)
    b.modes({"heat":1,"dry":2,"cool":3,"fan":7,"auto":8})
    b.fans({"auto":0,"quiet":1,"low":2,"med":3,"high":5})
    b.temp(16, 31)
    b.add_bool("power","setPower"); b.add_bool("swing_v","setSwingVertical")
    b.add_bool("sleep","setSleep"); b.add_bool("turbo","setTurbo")
    b.gen_commands(); b.save("teknopoint")

def generate():
    gen_tcl112ac(); gen_teknopoint()

if __name__ == "__main__":
    generate()
