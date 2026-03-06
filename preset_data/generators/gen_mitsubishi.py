"""Mitsubishi family generators — mitsubishi_ac, mitsubishi112, mitsubishi136."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def gen_mitsubishi_ac():
    b = PresetBuilder("MITSUBISHI_AC", "state", ["Mitsubishi Electric"], 144)
    b.modes({"heat":1,"dry":2,"cool":3,"auto":4,"fan":7})
    b.fans({"auto":0,"max":5,"real_max":4,"quiet":6})
    b.temp(16, 31)
    b.add_bool("power","setPower")
    b.add_enum("swing_v",{
        "auto":0,"highest":1,"high":2,"middle":3,"low":4,"lowest":5,"swing":7
    },"setVane")
    b.add_enum("vane_left",{
        "auto":0,"highest":1,"high":2,"middle":3,"low":4,"lowest":5,"swing":7
    },"setVaneLeft")
    b.add_enum("swing_h",{
        "left_max":1,"left":2,"middle":3,"right":4,"right_max":5,"wide":6,"auto":8
    },"setWideVane")
    b.add_bool("isee","setISee"); b.add_bool("ecocool","setEcocool")
    b.add_bool("natural_flow","setNaturalFlow"); b.add_bool("isave_10c","setISave10C")
    b.add_bool("absense_detect","setAbsenseDetect")
    b.add_enum("direct_indirect",{"off":0,"indirect":1,"direct":3},"setDirectIndirect")
    b.add_bool("weekly_timer","setWeeklyTimerEnabled")
    b.add_enum("timer",{
        "off":0,"start":5,"stop":3,"start_stop":7
    },"setTimer")
    b.add_bool("half_degree","setHalfDegree")
    for k,v in [("auto",0),("highest",1),("high",2),("middle",3),("low",4),("lowest",5),("swing",7)]:
        b.swing_v(k,v)
    for k,v in [("left_max",1),("left",2),("middle",3),("right",4),("right_max",5),("wide",6),("auto",8)]:
        b.swing_h(k,v)
    b.gen_commands(); b.save("mitsubishi_ac")

def gen_mitsubishi136():
    b = PresetBuilder("MITSUBISHI136", "state", ["Mitsubishi Electric"], 136)
    b.modes({"fan":0,"cool":1,"heat":2,"auto":3,"dry":5})
    b.fans({"min":0,"low":1,"med":2,"max":3})
    b.temp(17, 30)
    b.add_bool("power","setPower"); b.add_bool("quiet","setQuiet")
    b.add_enum("swing_v",{
        "lowest":0,"low":1,"high":2,"highest":3,"auto":12
    },"setSwingV")
    for k,v in [("lowest",0),("low",1),("high",2),("highest",3),("auto",12)]:
        b.swing_v(k,v)
    b.gen_commands(); b.save("mitsubishi136")

def gen_mitsubishi112():
    b = PresetBuilder("MITSUBISHI112", "state", ["Mitsubishi Electric"], 112)
    b.modes({"heat":1,"dry":2,"cool":3,"auto":7})
    b.fans({"max":0,"min":2,"low":3,"med":5})
    b.temp(16, 31)
    b.add_bool("power","setPower"); b.add_bool("quiet","setQuiet")
    b.add_enum("swing_v",{
        "highest":1,"high":2,"middle":3,"low":4,"lowest":5,"auto":7
    },"setSwingV")
    b.add_enum("swing_h",{
        "left_max":1,"left":2,"middle":3,"right":4,"right_max":5,"wide":8,"auto":12
    },"setSwingH")
    for k,v in [("highest",1),("high",2),("middle",3),("low",4),("lowest",5),("auto",7)]:
        b.swing_v(k,v)
    for k,v in [("left_max",1),("left",2),("middle",3),("right",4),("right_max",5),("wide",8),("auto",12)]:
        b.swing_h(k,v)
    b.gen_commands(); b.save("mitsubishi112")

def generate():
    gen_mitsubishi_ac(); gen_mitsubishi136(); gen_mitsubishi112()

if __name__ == "__main__":
    generate()
