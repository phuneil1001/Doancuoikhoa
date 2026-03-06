"""Hitachi family generators — hitachi_ac, ac1, ac264, ac296, ac344, ac424."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def gen_hitachi_ac():
    b = PresetBuilder("HITACHI_AC", "state", ["Hitachi"], 224)
    b.modes({"auto":2,"heat":3,"cool":4,"dry":5,"fan":12})
    b.fans({"auto":1,"low":2,"med":3,"high":5})
    b.temp(16, 32)
    b.add_bool("power","setPower")
    b.add_bool("swing_v","setSwingVertical")
    b.add_bool("swing_h","setSwingHorizontal")
    b.gen_commands(); b.save("hitachi_ac")

def gen_hitachi_ac1():
    b = PresetBuilder("HITACHI_AC1", "state", ["Hitachi"], 104)
    b.modes({"dry":2,"fan":4,"cool":6,"heat":9,"auto":14})
    b.fans({"auto":1,"high":2,"med":4,"low":8})
    b.temp(16, 32)
    b.add_bool("power","setPower"); b.add_bool("power_toggle","setPowerToggle")
    b.add_bool("swing_v","setSwingV"); b.add_bool("swing_h","setSwingH")
    b.add_bool("swing_toggle","setSwingToggle")
    b.add_enum("sleep",{"off":0,"sleep1":1,"sleep2":2,"sleep3":3,"sleep4":4},"setSleep")
    b.add_enum("model",{"A":2,"B":1},"setModel")
    b.add_range("timer_on",0,1440,"minutes","setOnTimer")
    b.add_range("timer_off",0,1440,"minutes","setOffTimer")
    b.gen_commands(); b.save("hitachi_ac1")

def gen_hitachi_ac424():
    b = PresetBuilder("HITACHI_AC424", "state", ["Hitachi"], 424)
    b.modes({"fan":1,"cool":3,"dry":5,"heat":6})
    b.fans({"min":1,"low":2,"medium":3,"high":4,"auto":5,"max":6})
    b.temp(16, 32)
    b.add_bool("power","setPower")
    b.add_bool("swing_v","setSwingVToggle")
    b.add_enum("button",{
        "power_mode":0x13,"fan":0x42,"temp_down":0x43,
        "temp_up":0x44,"swing_v":0x81,"swing_h":0x8C
    },"setButton")
    b.gen_commands(); b.save("hitachi_ac424")

def gen_hitachi_ac344():
    b = PresetBuilder("HITACHI_AC344", "state", ["Hitachi"], 344)
    b.modes({"fan":1,"cool":3,"dry":5,"heat":6})
    b.fans({"min":1,"low":2,"medium":3,"high":4,"auto":5,"max":6})
    b.temp(16, 32)
    b.add_bool("power","setPower"); b.add_bool("swing_v","setSwingV")
    b.add_enum("swing_h",{
        "auto":0,"right_max":1,"right":2,"middle":3,"left":4,"left_max":5
    },"setSwingH")
    for k,v in [("auto",0),("right_max",1),("right",2),("middle",3),("left",4),("left_max",5)]:
        b.swing_h(k,v)
    b.gen_commands(); b.save("hitachi_ac344")

def gen_hitachi_ac264():
    b = PresetBuilder("HITACHI_AC264", "state", ["Hitachi"], 264)
    b.modes({"fan":1,"cool":3,"dry":5,"heat":6})
    b.fans({"min":1,"low":1,"medium":3,"high":4,"auto":5})
    b.temp(16, 32)
    b.add_bool("power","setPower"); b.add_bool("swing_v","setSwingV")
    b.gen_commands(); b.save("hitachi_ac264")

def gen_hitachi_ac296():
    b = PresetBuilder("HITACHI_AC296", "state", ["Hitachi"], 296)
    b.modes({"cool":3,"dry_cool":4,"dehumidify":5,"heat":6,"auto":7,
             "auto_dehumidify":9,"quick_laundry":10,"condensation":12})
    b.fans({"silent":1,"low":2,"medium":3,"high":4,"auto":5})
    b.temp(16, 31)
    b.add_bool("power","setPower")
    b.gen_commands(); b.save("hitachi_ac296")

def generate():
    gen_hitachi_ac(); gen_hitachi_ac1(); gen_hitachi_ac424()
    gen_hitachi_ac344(); gen_hitachi_ac264(); gen_hitachi_ac296()

if __name__ == "__main__":
    generate()
