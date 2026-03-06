"""Haier family generators — haier_ac, haier_ac176, haier_ac_yrw02, haier_ac160."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def gen_haier_ac():
    b = PresetBuilder("HAIER_AC", "state", ["Haier"], 72)
    b.modes({"auto":0,"cool":1,"dry":2,"heat":3,"fan":4})
    b.fans({"auto":0,"low":1,"med":2,"high":3})
    b.temp(16, 30)
    b.add_enum("command",{
        "off":0,"on":1,"mode":2,"fan":3,"temp_up":6,"temp_down":7,
        "sleep":8,"timer_set":9,"timer_cancel":10,"health":12,"swing":13
    },"setCommand")
    b.add_bool("power","setPower")
    b.add_enum("swing_v",{"off":0,"up":1,"down":2,"change":3},"setSwingV")
    b.add_bool("sleep","setSleep"); b.add_bool("health","setHealth")
    b.add_range("timer_on",0,1439,"minutes","setOnTimer")
    b.add_range("timer_off",0,1439,"minutes","setOffTimer")
    for k,v in [("off",0),("up",1),("down",2),("change",3)]:
        b.swing_v(k,v)
    b.gen_commands(); b.save("haier_ac")

def gen_haier_ac176():
    b = PresetBuilder("HAIER_AC176", "state", ["Haier"], 176)
    b.modes({"auto":0,"cool":1,"dry":2,"heat":4,"fan":6})
    b.fans({"high":1,"med":2,"low":3,"auto":5})
    b.temp(16, 30)
    b.add_bool("power","setPower"); b.add_bool("turbo","setTurbo")
    b.add_bool("quiet","setQuiet"); b.add_bool("health","setHealth")
    b.add_bool("sleep","setSleep"); b.add_bool("lock","setLock")
    b.add_bool("fahrenheit","setUseFahrenheit")
    b.add_enum("swing_v",{
        "off":0,"top":1,"middle":2,"bottom":3,"down":0xA,"auto":0xC
    },"setSwingV")
    b.add_enum("swing_h",{
        "middle":0,"left_max":3,"left":4,"right":5,"right_max":6,"auto":7
    },"setSwingH")
    b.add_enum("button",{
        "temp_up":0,"temp_down":1,"swing_v":2,"swing_h":3,"fan":4,
        "power":5,"mode":6,"health":7,"turbo":8,"sleep":11,"timer":16,"lock":20,"cfab":26
    },"setButton")
    b.add_range("timer_on",0,1440,"minutes","setOnTimer")
    b.add_range("timer_off",0,1440,"minutes","setOffTimer")
    for k,v in [("off",0),("top",1),("middle",2),("bottom",3),("down",0xA),("auto",0xC)]:
        b.swing_v(k,v)
    for k,v in [("middle",0),("left_max",3),("left",4),("right",5),("right_max",6),("auto",7)]:
        b.swing_h(k,v)
    b.gen_commands(); b.save("haier_ac176")

def gen_haier_ac_yrw02():
    b = PresetBuilder("HAIER_AC_YRW02", "state", ["Haier"], 176)
    b.modes({"auto":0,"cool":1,"dry":2,"heat":4,"fan":6})
    b.fans({"high":1,"med":2,"low":3,"auto":5})
    b.temp(16, 30)
    b.add_bool("power","setPower"); b.add_bool("turbo","setTurbo")
    b.add_bool("quiet","setQuiet"); b.add_bool("health","setHealth")
    b.add_bool("sleep","setSleep"); b.add_bool("lock","setLock")
    b.add_bool("fahrenheit","setUseFahrenheit")
    b.add_enum("swing_v",{
        "off":0,"top":1,"middle":2,"bottom":3,"down":0xA,"auto":0xC
    },"setSwingV")
    b.add_enum("swing_h",{
        "middle":0,"left_max":3,"left":4,"right":5,"right_max":6,"auto":7
    },"setSwingH")
    b.add_enum("button",{
        "temp_up":0,"temp_down":1,"swing_v":2,"swing_h":3,"fan":4,
        "power":5,"mode":6,"health":7,"turbo":8,"sleep":11,"timer":16,"lock":20
    },"setButton")
    b.add_range("timer_on",0,1440,"minutes","setOnTimer")
    b.add_range("timer_off",0,1440,"minutes","setOffTimer")
    for k,v in [("off",0),("top",1),("middle",2),("bottom",3),("down",0xA),("auto",0xC)]:
        b.swing_v(k,v)
    for k,v in [("middle",0),("left_max",3),("left",4),("right",5),("right_max",6),("auto",7)]:
        b.swing_h(k,v)
    b.gen_commands(); b.save("haier_ac_yrw02")

def gen_haier_ac160():
    b = PresetBuilder("HAIER_AC160", "state", ["Haier"], 160)
    b.modes({"auto":0,"cool":1,"dry":2,"heat":4,"fan":6})
    b.fans({"high":1,"med":2,"low":3,"auto":5})
    b.temp(16, 30)
    b.add_bool("power","setPower"); b.add_bool("turbo","setTurbo")
    b.add_bool("quiet","setQuiet"); b.add_bool("health","setHealth")
    b.add_bool("sleep","setSleep"); b.add_bool("clean","setClean")
    b.add_bool("light","setLightToggle"); b.add_bool("aux_heating","setAuxHeating")
    b.add_bool("lock","setLock")
    b.add_enum("swing_v",{
        "off":0,"top":1,"highest":2,"low":3,"high":4,"middle":6,"lowest":8,"auto":12
    },"setSwingV")
    for k,v in [("off",0),("top",1),("highest",2),("low",3),("high",4),
                ("middle",6),("lowest",8),("auto",12)]:
        b.swing_v(k,v)
    b.gen_commands(); b.save("haier_ac160")

def generate():
    gen_haier_ac(); gen_haier_ac176(); gen_haier_ac_yrw02(); gen_haier_ac160()

if __name__ == "__main__":
    generate()
