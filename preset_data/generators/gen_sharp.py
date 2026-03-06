"""Sharp AC generator — state-based, 104-bit."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def generate():
    b = PresetBuilder("SHARP_AC", "state", ["Sharp"], 104)
    b.modes({"auto":0,"cool":2,"dry":3,"heat":1})
    b.fans({"auto":2,"min":4,"low":3,"high":5,"max":7})
    b.temp(15, 30)
    b.add_bool("power","setPower"); b.add_bool("ion","setIon")
    b.add_bool("clean","setClean"); b.add_bool("turbo","setTurbo")
    b.add_enum("econo",{"on":0x04,"off":0x00},"setSpecial")
    b.add_enum("light",{"toggle":0x08},"setSpecial")
    b.add_enum("swing_v",{
        "ignore":0,"high":1,"off":2,"mid":3,"low":4,"last":5,"lowest":6,"toggle":7
    },"setSwingV")
    b.add_enum("special",{
        "power":0x00,"turbo":0x01,"temp_econo":0x04,"fan":0x05,
        "swing":0x06,"timer":0xC0,"timer_half_hour":0xDE
    },"setSpecial")
    b.add_range("timer",0,720,"minutes","setTimer")
    for k,v in [("ignore",0),("high",1),("off",2),("mid",3),("low",4),
                ("last",5),("lowest",6),("toggle",7)]:
        b.swing_v(k,v)
    b.special("power_on","Bật nguồn (từ tắt)",power_special=1)
    b.special("power_off","Tắt nguồn",power_special=2)
    b.special("turbo_on","Turbo bật",special=0x01)
    b.special("econo_on","Tiết kiệm bật",special=0x04)
    b.special("fan_mode","Chế độ quạt",special=0x05)
    b.special("swing_adj","Điều chỉnh gió",special=0x06)
    b.gen_commands(); b.save("sharp_ac")

if __name__ == "__main__":
    generate()
