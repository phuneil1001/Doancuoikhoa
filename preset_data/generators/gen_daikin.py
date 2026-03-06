"""Daikin family generators – 8 variants: daikin, daikin2, daikin64, daikin128,
daikin152, daikin160, daikin176, daikin216."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

# ── shared Daikin base mode/fan ──
_BASE_MODES = {"auto": 0, "dry": 2, "cool": 3, "heat": 4, "fan": 6}
_BASE_FANS  = {"min": 1, "med": 3, "max": 5, "auto": 10, "quiet": 11}

def gen_daikin():
    b = PresetBuilder("DAIKIN", "state", ["Daikin"], 280)
    b.modes(_BASE_MODES); b.fans(_BASE_FANS); b.temp(10, 32)
    b.add_bool("power","setPower"); b.add_bool("quiet","setQuiet")
    b.add_bool("powerful","setPowerful"); b.add_bool("econo","setEcono")
    b.add_bool("mold","setMold"); b.add_bool("comfort","setComfort")
    b.add_bool("sensor","setSensor"); b.add_bool("weekly_timer","setWeeklyTimerEnable")
    b.add_enum("swing_v",{"on":15,"off":0},"setSwingVertical")
    b.add_enum("light",{"bright":1,"dim":2,"off":3},"setLight")
    b.add_enum("beep",{"quiet":1,"loud":2,"off":3},"setBeep")
    b.add_range("timer_on",0,1439,"minutes","enableOnTimer")
    b.add_range("timer_off",0,1439,"minutes","enableOffTimer")
    b.swing_v("auto",15); b.swing_v("off",0)
    b.gen_commands(); b.save("daikin")

def gen_daikin2():
    b = PresetBuilder("DAIKIN2", "state", ["Daikin"], 312)
    b.modes(_BASE_MODES); b.fans(_BASE_FANS); b.temp(10, 32)
    b.add_bool("power","setPower"); b.add_bool("quiet","setQuiet")
    b.add_bool("powerful","setPowerful"); b.add_bool("econo","setEcono")
    b.add_bool("eye","setEye"); b.add_bool("eye_auto","setEyeAuto")
    b.add_bool("purify","setPurify"); b.add_bool("mold","setMold")
    b.add_bool("clean","setClean"); b.add_bool("fresh_air","setFreshAir")
    b.add_enum("swing_v",{
        "highest":1,"high":2,"upper_middle":3,"lower_middle":4,
        "low":5,"lowest":6,"breeze":0xC,"circulate":0xD,"off":0xE,"auto":0xF
    },"setSwingVertical")
    b.add_enum("swing_h",{
        "wide":0xA3,"left_max":0xA8,"left":0xA9,"middle":0xAA,
        "right":0xAB,"right_max":0xAC,"auto":0xBE,"off":0xBF
    },"setSwingHorizontal")
    b.add_enum("humidity",{
        "off":0,"heat_low":40,"heat_med":45,"heat_high":50,
        "dry_low":50,"dry_med":55,"dry_high":60,"auto":255
    },"setHumidity")
    b.add_enum("light",{"bright":1,"dim":2,"off":3},"setLight")
    b.add_enum("beep",{"quiet":1,"loud":2,"off":3},"setBeep")
    b.add_range("sleep_timer",0,1439,"minutes","enableSleepTimer")
    b.add_range("timer_on",0,1439,"minutes","enableOnTimer")
    b.add_range("timer_off",0,1439,"minutes","enableOffTimer")
    for k,v in [("highest",1),("high",2),("upper_middle",3),("lower_middle",4),
                ("low",5),("lowest",6),("breeze",0xC),("circulate",0xD),("off",0xE),("auto",0xF)]:
        b.swing_v(k,v)
    for k,v in [("wide",0xA3),("left_max",0xA8),("left",0xA9),("middle",0xAA),
                ("right",0xAB),("right_max",0xAC),("auto",0xBE),("off",0xBF)]:
        b.swing_h(k,v)
    b.special("humidity_off","Tắt hút ẩm",humidity=0)
    b.special("humidity_low","Hút ẩm thấp",humidity=40)
    b.special("humidity_med","Hút ẩm vừa",humidity=45)
    b.special("humidity_high","Hút ẩm cao",humidity=50)
    b.special("humidity_auto","Hút ẩm tự động",humidity=255)
    b.gen_commands(); b.save("daikin2")

def gen_daikin64():
    b = PresetBuilder("DAIKIN64", "state", ["Daikin"], 64)
    b.modes({"dry":1,"cool":2,"fan":4,"heat":8})
    b.fans({"auto":1,"low":8,"med":4,"high":2,"quiet":9,"turbo":3})
    b.temp(16,30)
    b.add_bool("power_toggle","setPowerToggle")
    b.add_bool("swing_v","setSwingVertical")
    b.add_bool("sleep","setSleep")
    b.add_bool("quiet","setQuiet")
    b.add_bool("turbo","setTurbo")
    b.add_range("timer",0,1439,"minutes","setTimer")
    b.gen_commands(); b.save("daikin64")

def gen_daikin128():
    b = PresetBuilder("DAIKIN128", "state", ["Daikin"], 128)
    b.modes({"dry":1,"cool":2,"fan":4,"heat":8,"auto":10})
    b.fans({"auto":1,"high":2,"powerful":3,"med":4,"low":8,"quiet":9})
    b.temp(16,30)
    b.add_bool("power_toggle","setPowerToggle")
    b.add_bool("swing_v","setSwingVertical")
    b.add_bool("sleep","setSleep")
    b.add_bool("econo","setEcono")
    b.add_bool("quiet","setQuiet")
    b.add_bool("powerful","setPowerful")
    b.add_enum("light",{"wall":8,"ceiling":1},"setLightToggle")
    b.add_range("timer_on",0,1439,"minutes","setOnTimer")
    b.add_range("timer_off",0,1439,"minutes","setOffTimer")
    b.gen_commands(); b.save("daikin128")

def gen_daikin152():
    b = PresetBuilder("DAIKIN152", "state", ["Daikin"], 152)
    b.modes(_BASE_MODES); b.fans(_BASE_FANS); b.temp(10,32)
    b.add_bool("power","setPower"); b.add_bool("swing_v","setSwingV")
    b.add_bool("quiet","setQuiet"); b.add_bool("powerful","setPowerful")
    b.add_bool("econo","setEcono"); b.add_bool("sensor","setSensor")
    b.add_bool("comfort","setComfort")
    b.gen_commands(); b.save("daikin152")

def gen_daikin160():
    b = PresetBuilder("DAIKIN160", "state", ["Daikin"], 160)
    b.modes(_BASE_MODES); b.fans(_BASE_FANS); b.temp(10,32)
    b.add_bool("power","setPower")
    b.add_enum("swing_v",{
        "lowest":1,"low":2,"middle":3,"high":4,"highest":5,"auto":0xF
    },"setSwingVertical")
    for k,v in [("lowest",1),("low",2),("middle",3),("high",4),("highest",5),("auto",0xF)]:
        b.swing_v(k,v)
    b.gen_commands(); b.save("daikin160")

def gen_daikin176():
    b = PresetBuilder("DAIKIN176", "state", ["Daikin"], 176)
    b.modes({"fan":0,"heat":1,"cool":2,"auto":3,"dry":7})
    b.fans({"auto":0,"low":1,"med":2,"max":3})
    b.temp(10,32)
    b.add_bool("power","setPower")
    b.add_enum("swing_h",{"auto":5,"off":6},"setSwingHorizontal")
    b.swing_h("auto",5); b.swing_h("off",6)
    b.gen_commands(); b.save("daikin176")

def gen_daikin216():
    b = PresetBuilder("DAIKIN216", "state", ["Daikin"], 216)
    b.modes(_BASE_MODES); b.fans(_BASE_FANS); b.temp(10,32)
    b.add_bool("power","setPower"); b.add_bool("quiet","setQuiet")
    b.add_bool("powerful","setPowerful")
    b.add_enum("swing_v",{"on":0xF,"off":0},"setSwingVertical")
    b.add_enum("swing_h",{"on":0xF,"off":0},"setSwingHorizontal")
    b.swing_v("auto",0xF); b.swing_v("off",0)
    b.swing_h("auto",0xF); b.swing_h("off",0)
    b.gen_commands(); b.save("daikin216")

def generate():
    gen_daikin(); gen_daikin2(); gen_daikin64(); gen_daikin128()
    gen_daikin152(); gen_daikin160(); gen_daikin176(); gen_daikin216()

if __name__ == "__main__":
    generate()
