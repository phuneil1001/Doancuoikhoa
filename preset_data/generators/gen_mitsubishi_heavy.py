"""MitsubishiHeavy generators — 152-bit and 88-bit."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def gen_152():
    b = PresetBuilder("MITSUBISHI_HEAVY_152", "state", ["Mitsubishi Heavy"], 152)
    b.modes({"auto":0,"cool":1,"dry":2,"fan":3,"heat":4})
    b.fans({"auto":0,"low":1,"med":2,"high":3,"max":4,"econo":6,"turbo":8})
    b.temp(17, 31)
    b.add_bool("power","setPower"); b.add_bool("night","setNight")
    b.add_bool("silent","setSilent"); b.add_bool("3d","set3D")
    b.add_bool("filter","setFilter"); b.add_bool("clean","setClean")
    b.add_bool("turbo","setTurbo"); b.add_bool("econo","setEcono")
    b.add_enum("swing_v",{
        "auto":0,"highest":1,"high":2,"middle":3,"low":4,"lowest":5,"off":6
    },"setSwingVertical")
    b.add_enum("swing_h",{
        "auto":0,"left_max":1,"left":2,"middle":3,"right":4,"right_max":5,
        "right_left":6,"left_right":7,"off":8
    },"setSwingHorizontal")
    for k,v in [("auto",0),("highest",1),("high",2),("middle",3),("low",4),("lowest",5),("off",6)]:
        b.swing_v(k,v)
    for k,v in [("auto",0),("left_max",1),("left",2),("middle",3),("right",4),
                ("right_max",5),("right_left",6),("left_right",7),("off",8)]:
        b.swing_h(k,v)
    b.gen_commands(); b.save("mitsubishi_heavy_152")

def gen_88():
    b = PresetBuilder("MITSUBISHI_HEAVY_88", "state", ["Mitsubishi Heavy"], 88)
    b.modes({"auto":0,"cool":1,"dry":2,"fan":3,"heat":4})
    b.fans({"auto":0,"low":2,"med":3,"high":4,"turbo":6,"econo":7})
    b.temp(17, 31)
    b.add_bool("power","setPower"); b.add_bool("turbo","setTurbo")
    b.add_bool("econo","setEcono"); b.add_bool("3d","set3D")
    b.add_bool("clean","setClean")
    b.add_enum("swing_v",{
        "off":0,"high":1,"middle":3,"auto":4,"low":5,"highest":6,"lowest":7
    },"setSwingVertical")
    b.add_enum("swing_h",{
        "off":0,"left_max":1,"right_max":2,"left":5,"left_right":6,
        "auto":8,"middle":9,"right":13,"right_left":10,"3d":14
    },"setSwingHorizontal")
    for k,v in [("off",0),("high",1),("middle",3),("auto",4),("low",5),("highest",6),("lowest",7)]:
        b.swing_v(k,v)
    for k,v in [("off",0),("left_max",1),("right_max",2),("left",5),("left_right",6),
                ("auto",8),("middle",9),("right",13),("right_left",10),("3d",14)]:
        b.swing_h(k,v)
    b.gen_commands(); b.save("mitsubishi_heavy_88")

def generate():
    gen_152(); gen_88()

if __name__ == "__main__":
    generate()
