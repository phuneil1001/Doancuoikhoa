"""Remaining state-based protocols:
kelon168, mirage, rhoss, sanyo_ac, technibel, toshiba, trotec/trotec_3550,
truma, voltas, whirlpool, york, ecoclim, eurom."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def gen_kelon168():
    b = PresetBuilder("KELON168", "state", ["Kelon","Hisense"], 168)
    b.modes({"heat":0,"smart":1,"cool":2,"dry":3,"fan":4})
    b.fans({"auto":0,"min":1,"low":2,"medium":3,"high":4,"max":5})
    b.temp(16, 32)
    b.add_bool("power","setPower"); b.add_bool("swing_v","setSwing")
    b.add_bool("turbo","setSuper"); b.add_bool("sleep","setSleep")
    b.add_bool("light","setLight")
    b.add_enum("command",{
        "light":0,"power":1,"temp":2,"sleep":3,"super":4,
        "on_timer":5,"mode":6,"swing":7,"ifeel":0x0D,"fan_speed":0x11,"off_timer":0x1D
    },"setCommand")
    b.add_range("timer_on",0,1439,"minutes","setOnTimer")
    b.add_range("timer_off",0,1439,"minutes","setOffTimer")
    b.gen_commands(); b.save("kelon168")

def gen_mirage():
    b = PresetBuilder("MIRAGE", "state", ["Mirage"], 120)
    b.modes({"heat":1,"cool":2,"dry":3,"recycle":4,"fan":5})
    b.fans({"auto":0,"high":1,"med":2,"low":3})
    b.temp(16, 32)
    b.add_bool("power","setPower"); b.add_bool("turbo","setTurbo")
    b.add_bool("light","setLight"); b.add_bool("sleep","setSleep")
    b.add_bool("clean_toggle","setCleanToggle"); b.add_bool("filter","setFilter")
    b.add_bool("ifeel","setIFeel")
    b.add_enum("swing_v",{
        "off":0,"lowest":3,"low":5,"middle":7,"high":9,"highest":11,"auto":13
    },"setSwingV")
    b.add_bool("swing_h","setSwingH")
    for k,v in [("off",0),("lowest",3),("low",5),("middle",7),("high",9),("highest",11),("auto",13)]:
        b.swing_v(k,v)
    b.gen_commands(); b.save("mirage")

def gen_rhoss():
    b = PresetBuilder("RHOSS", "state", ["Rhoss"], 96)
    b.modes({"heat":1,"cool":2,"dry":3,"fan":4,"auto":5})
    b.fans({"auto":0,"min":1,"med":2,"max":3})
    b.temp(16, 30)
    b.add_enum("power",{"on":2,"off":1},"setPower")
    b.add_bool("swing_v","setSwing")
    b.gen_commands(); b.save("rhoss")

def gen_sanyo_ac():
    b = PresetBuilder("SANYO_AC", "state", ["Sanyo"], 72)
    b.modes({"heat":1,"cool":2,"dry":3,"auto":4})
    b.fans({"auto":0,"high":1,"low":2,"medium":3})
    b.temp(16, 30)
    b.add_enum("power",{"on":2,"off":1},"setPower")
    b.add_enum("swing_v",{
        "auto":0,"lowest":2,"low":3,"lower_middle":4,
        "upper_middle":5,"high":6,"highest":7
    },"setSwingV")
    b.add_bool("sleep","setSleep")
    b.add_enum("sensor",{"remote":0,"ac_unit":1},"setSensor")
    b.add_bool("beep","setBeep")
    b.add_range("timer_off",0,15,"hours","setOffTimer")
    for k,v in [("auto",0),("lowest",2),("low",3),("lower_middle",4),
                ("upper_middle",5),("high",6),("highest",7)]:
        b.swing_v(k,v)
    b.gen_commands(); b.save("sanyo_ac")

def gen_technibel():
    b = PresetBuilder("TECHNIBEL_AC", "state", ["Technibel"], 56)
    b.modes({"cool":1,"dry":2,"fan":4,"heat":8})
    b.fans({"low":1,"medium":2,"high":4})
    b.temp(16, 31)
    b.add_bool("power","setPower"); b.add_bool("swing_v","setSwing")
    b.add_bool("sleep","setSleep")
    b.add_range("timer",0,24,"hours","setTimer")
    b.gen_commands(); b.save("technibel_ac")

def gen_toshiba():
    b = PresetBuilder("TOSHIBA_AC", "state", ["Toshiba"], 72)
    b.modes({"auto":0,"cool":1,"dry":2,"heat":3,"fan":4})
    b.fans({"auto":0,"min":1,"med":3,"max":5})
    b.temp(17, 30)
    b.add_bool("power","setPower")
    b.add_enum("swing_v",{"step":0,"on":1,"off":2,"toggle":4},"setSwing")
    b.add_bool("turbo","setTurbo")
    b.add_enum("econo",{"on":3,"off":0},"setEcono")
    b.add_bool("filter","setFilter")
    for k,v in [("step",0),("on",1),("off",2),("toggle",4)]:
        b.swing_v(k,v)
    b.gen_commands(); b.save("toshiba_ac")

def gen_trotec():
    b = PresetBuilder("TROTEC", "state", ["Trotec PAC 3200"], 72)
    b.modes({"auto":0,"cool":1,"dry":2,"fan":3})
    b.fans({"low":1,"med":2,"high":3})
    b.temp(18, 32)
    b.add_bool("power","setPower"); b.add_bool("sleep","setSleep")
    b.add_range("timer",0,23,"hours","setTimer")
    b.gen_commands(); b.save("trotec")

def gen_trotec_3550():
    b = PresetBuilder("TROTEC_3550", "state", ["Trotec PAC 3550 Pro"], 72)
    b.modes({"auto":0,"cool":1,"dry":2,"fan":3})
    b.fans({"low":1,"med":2,"high":3})
    b.temp(16, 30)
    b.add_bool("power","setPower"); b.add_bool("swing_v","setSwingV")
    b.add_bool("sleep","setSleep")
    b.add_range("timer",0,1440,"minutes","setTimer")
    b.gen_commands(); b.save("trotec_3550")

def gen_truma():
    b = PresetBuilder("TRUMA", "state", ["Truma Aventa"], 72)
    b.modes({"auto":0,"cool":2,"fan":3})
    b.fans({"quiet":3,"high":4,"med":5,"low":6})
    b.temp(16, 31)
    b.add_bool("power","setPower"); b.add_bool("quiet","setQuiet")
    b.gen_commands(); b.save("truma")

def gen_voltas():
    b = PresetBuilder("VOLTAS", "state", ["Voltas"], 80)
    b.modes({"fan":1,"heat":2,"dry":4,"cool":8})
    b.fans({"high":1,"med":2,"low":4,"auto":7})
    b.temp(16, 30)
    b.add_bool("power","setPower"); b.add_bool("swing_v","setSwingV")
    b.add_bool("swing_h","setSwingH"); b.add_bool("turbo","setTurbo")
    b.add_bool("light","setLight"); b.add_bool("sleep","setSleep")
    b.add_bool("econo","setEcono")
    b.gen_commands(); b.save("voltas")

def gen_whirlpool():
    b = PresetBuilder("WHIRLPOOL_AC", "state", ["Whirlpool"], 168)
    b.modes({"heat":0,"auto":1,"cool":2,"dry":3,"fan":4})
    b.fans({"auto":0,"high":1,"medium":2,"low":3})
    b.temp(18, 32)
    b.add_bool("power","setPowerToggle"); b.add_bool("swing_v","setSwing")
    b.add_bool("light","setLight"); b.add_bool("sleep","setSleep")
    b.add_bool("super","setSuper")
    b.add_bool("ifeel","setCommand")
    b.add_bool("6th_sense","setCommand")
    b.add_enum("command",{
        "light":0,"power":1,"temp":2,"sleep":3,"super":4,
        "on_timer":5,"mode":6,"swing":7,"ifeel":0x0D,
        "fan_speed":0x11,"6th_sense":0x17,"off_timer":0x1D
    },"setCommand")
    b.add_range("timer_on",0,1440,"minutes","setOnTimer")
    b.add_range("timer_off",0,1440,"minutes","setOffTimer")
    b.gen_commands(); b.save("whirlpool_ac")

def gen_york():
    b = PresetBuilder("YORK", "state", ["York"], 136)
    b.modes({"heat":1,"cool":2,"dry":3,"fan":4,"auto":8})
    b.fans({"low":1,"medium":2,"high":3,"auto":8})
    b.temp(18, 32)
    b.add_bool("power","setPowerToggle"); b.add_bool("swing_v","setSwingV")
    b.add_range("timer_on",0,1440,"minutes","setOnTimer")
    b.add_range("timer_off",0,1440,"minutes","setOffTimer")
    b.gen_commands(); b.save("york")

def gen_ecoclim():
    b = PresetBuilder("ECOCLIM", "state", ["Ecoclim"], 56)
    b.modes({"auto":0,"cool":1,"dry":2,"recycle":3,"fan":4,"heat":5,"sleep_mode":7})
    b.fans({"min":0,"med":1,"max":2,"auto":3})
    b.temp(5, 36)
    b.add_bool("power","setPower")
    b.add_range("sensor_temp",5,36,"°C","setSensorTemp")
    b.add_range("timer_on",0,1440,"minutes","setOnTimer")
    b.add_range("timer_off",0,1440,"minutes","setOffTimer")
    b.gen_commands(); b.save("ecoclim")

def gen_eurom():
    b = PresetBuilder("EUROM", "state", ["Eurom"], 48)
    b.modes({"cool":1,"heat":4,"dehumidify":0x72,"ventilate":0x73})
    b.fans({"low":0x10,"med":0x20,"high":0x40})
    b.temp(16, 32)
    b.add_bool("power","setPower"); b.add_bool("swing_v","setSwing")
    b.add_bool("sleep","setSleep"); b.add_bool("fahrenheit","setTempIsFahrenheit")
    b.add_range("timer_on",0,24,"hours","setOnTimer")
    b.add_range("timer_off",0,24,"hours","setOffTimer")
    b.gen_commands(); b.save("eurom")

def generate():
    gen_kelon168(); gen_mirage(); gen_rhoss(); gen_sanyo_ac()
    gen_technibel(); gen_toshiba(); gen_trotec(); gen_trotec_3550()
    gen_truma(); gen_voltas(); gen_whirlpool(); gen_york()
    gen_ecoclim(); gen_eurom()

if __name__ == "__main__":
    generate()
