"""TECO / Transcold / Vestel / Goodweather / Delonghi / Carrier_AC64
— value-based protocol generators."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def gen_teco():
    b = PresetBuilder("TECO", "value", ["Teco"], 35)
    b.modes({"auto":0,"cool":1,"dry":2,"fan":3,"heat":4})
    b.fans({"auto":0,"low":1,"med":2,"high":3})
    b.temp(16, 30)
    b.add_bool("power","setPower"); b.add_bool("sleep","setSleep")
    b.add_bool("swing","setSwing"); b.add_bool("light","setLight")
    b.add_bool("humid","setHumid"); b.add_bool("save","setSave")
    b.add_range("timer",0,1440,"minutes","setTimer")
    b.gen_commands(); b.save("teco")

def gen_transcold():
    b = PresetBuilder("TRANSCOLD", "value", ["Transcold"], 24)
    b.modes({"cool":6,"dry":12,"auto":14,"heat":10,"fan":2})
    b.fans({"min":9,"med":13,"max":11,"auto":15,"auto0":6})
    b.temp(18, 30)
    b.add_bool("power","setPower")
    b.add_toggle_cmd("swing",0xE76054,"setSwing")
    b.special("swing_toggle","Đảo gió (toggle)",value="0xE76054")
    b.gen_commands(); b.save("transcold")

def gen_vestel():
    b = PresetBuilder("VESTEL_AC", "value", ["Vestel","Rinnai"], 56)
    b.modes({"auto":0,"cool":1,"dry":2,"fan":3,"heat":4})
    b.fans({"auto":1,"low":5,"med":9,"high":11,"auto_cool":12,"auto_hot":13})
    b.temp(16, 30)
    b.add_bool("power","setPower")
    b.add_enum("swing",{"on":0xA,"off":0xF},"setSwing")
    b.add_enum("turbo_sleep",{"normal":1,"sleep":3,"turbo":7},"setTurboSleep")
    b.add_bool("turbo","setTurbo"); b.add_bool("sleep","setSleep")
    b.add_bool("ion","setIon")
    b.add_range("timer",0,1440,"minutes","setTimer")
    b.add_range("timer_on",0,1440,"minutes","setOnTimer")
    b.add_range("timer_off",0,1440,"minutes","setOffTimer")
    b.gen_commands(); b.save("vestel_ac")

def gen_goodweather():
    b = PresetBuilder("GOODWEATHER", "value", ["Goodweather"], 48)
    b.modes({"auto":0,"cool":1,"dry":2,"fan":3,"heat":4})
    b.fans({"auto":0,"high":1,"med":2,"low":3})
    b.temp(16, 31)
    b.add_bool("power","setPower"); b.add_bool("sleep","setSleep")
    b.add_bool("turbo","setTurbo"); b.add_bool("light","setLight")
    b.add_bool("airflow","setAirFlow"); b.add_bool("hold","setHold")
    b.add_enum("swing",{"fast":0,"slow":1,"off":2},"setSwing")
    b.add_enum("command",{
        "power":0,"mode":1,"up_temp":2,"down_temp":3,
        "swing":4,"fan":5,"timer":6,"airflow":7,
        "hold":8,"sleep":9,"turbo":10,"light":11
    },"setCommand")
    b.swing_v("fast",0); b.swing_v("slow",1); b.swing_v("off",2)
    b.gen_commands(); b.save("goodweather")

def gen_delonghi():
    b = PresetBuilder("DELONGHI_AC", "value", ["De'Longhi"], 64)
    b.modes({"cool":0,"dry":1,"fan":2,"auto":4})
    b.fans({"auto":0,"high":1,"med":2,"low":3})
    b.temp(18, 32)
    b.add_bool("power","setPower"); b.add_bool("boost","setBoost")
    b.add_bool("sleep","setSleep"); b.add_bool("fahrenheit","setTempUnit")
    b.add_range("timer_on",0,1439,"minutes","setOnTimer")
    b.add_range("timer_off",0,1439,"minutes","setOffTimer")
    b.gen_commands(); b.save("delonghi_ac")

def gen_carrier_ac64():
    b = PresetBuilder("CARRIER_AC64", "value", ["Carrier"], 64)
    b.modes({"heat":1,"cool":2,"fan":3})
    b.fans({"auto":0,"low":1,"medium":2,"high":3})
    b.temp(16, 30)
    b.add_bool("power","setPower"); b.add_bool("swing_v","setSwingV")
    b.add_bool("sleep","setSleep")
    b.add_range("timer_on",1,9,"hours","setOnTimer")
    b.add_range("timer_off",1,9,"hours","setOffTimer")
    b.gen_commands(); b.save("carrier_ac64")

def generate():
    gen_teco(); gen_transcold(); gen_vestel(); gen_goodweather()
    gen_delonghi(); gen_carrier_ac64()

if __name__ == "__main__":
    generate()
