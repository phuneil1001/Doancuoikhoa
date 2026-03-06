"""Airton / Amcor / Argo / Bosch144 / Corona generators."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def gen_airton():
    b = PresetBuilder("AIRTON", "state", ["Airton"], 56)
    b.modes({"auto":0,"cool":1,"dry":2,"fan":3,"heat":4})
    b.fans({"auto":0,"min":1,"low":2,"med":3,"high":4,"max":5})
    b.temp(16, 31)
    b.add_bool("power","setPower"); b.add_bool("swing_v","setSwingV")
    b.add_bool("turbo","setTurbo"); b.add_bool("econo","setEcono")
    b.add_bool("sleep","setSleep"); b.add_bool("health","setHealth")
    b.add_bool("light","setLight")
    b.swing_v("on",1); b.swing_v("off",0)
    b.gen_commands(); b.save("airton")

def gen_amcor():
    b = PresetBuilder("AMCOR", "state", ["Amcor"], 64)
    b.modes({"cool":1,"heat":2,"fan":3,"dry":4,"auto":5})
    b.fans({"min":1,"med":2,"max":3,"auto":4})
    b.temp(12, 32)
    b.add_enum("power",{"on":3,"off":12},"setPower")
    b.add_bool("max","setMax")
    b.gen_commands(); b.save("amcor")

def gen_argo():
    b = PresetBuilder("ARGO", "state", ["Argo"], 96)
    b.modes({"cool":1,"dry":2,"heat":3,"fan":4,"auto":5})
    b.fans({"auto":0,"lowest":1,"lower":2,"low":3,"medium":4,"high":5,"highest":6})
    b.temp(10, 32)
    b.add_bool("power","setPower"); b.add_bool("turbo","setMax")
    b.add_bool("night","setNight"); b.add_bool("econo","setEco")
    b.add_bool("filter","setFilter"); b.add_bool("light","setLight")
    b.add_bool("ifeel","setiFeel")
    b.add_enum("swing_v",{
        "auto":0,"1_highest":1,"2":2,"3":3,"4":4,"5":5,"6_lowest":6,"full":7
    },"setFlap")
    for k,v in [("auto",0),("highest",1),("high",2),("upper_middle",3),
                ("middle",4),("lower_middle",5),("lowest",6),("full",7)]:
        b.swing_v(k,v)
    b.add_range("sensor_temp",4,35,"°C","setSensorTemp")
    b.gen_commands(); b.save("argo")

def gen_bosch144():
    b = PresetBuilder("BOSCH144", "state", ["Bosch"], 144)
    b.modes({"cool":0,"fan":2,"dry":3,"auto":5,"heat":6})
    b.fans({"20pct":458,"40pct":276,"60pct":158,"80pct":104,"100pct":114,"auto":371,"auto0":51})
    b.temp(16, 30)
    b.add_bool("power","setPower")
    b.add_bool("quiet","setQuiet")
    b.add_bool("fahrenheit","setUseFahrenheit")
    b.gen_commands(); b.save("bosch144")

def gen_corona():
    b = PresetBuilder("CORONA_AC", "state", ["Corona"], 168)
    b.modes({"heat":0,"dry":1,"cool":2,"fan":3})
    b.fans({"auto":0,"low":1,"medium":2,"high":3})
    b.temp(17, 30)
    b.add_bool("power","setPower")
    b.add_bool("power_button","setPowerButton")
    b.add_bool("econo","setEcono")
    b.add_bool("swing_v_toggle","setSwingVToggle")
    b.add_range("timer_on",0,720,"minutes","setOnTimer")
    b.add_range("timer_off",0,720,"minutes","setOffTimer")
    b.gen_commands(); b.save("corona_ac")

def generate():
    gen_airton(); gen_amcor(); gen_argo(); gen_bosch144(); gen_corona()

if __name__ == "__main__":
    generate()
