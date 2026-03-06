"""Fujitsu AC generator — state-based, variable length."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def generate():
    b = PresetBuilder("FUJITSU_AC", "state", ["Fujitsu", "Nocria"], 128)
    b.modes({"auto":0,"cool":1,"dry":2,"fan":3,"heat":4})
    b.fans({"auto":0,"high":1,"med":2,"low":3,"quiet":4})
    b.temp(16, 30)
    b.add_bool("power","setPower")
    b.add_bool("clean","setClean")
    b.add_bool("filter","setFilter")
    b.add_bool("10cheat","set10CHeat")
    b.add_bool("outside_quiet","setOutsideQuiet")
    b.add_bool("fahrenheit","setCelsius")
    b.add_enum("swing",{
        "off":0,"vert":1,"horiz":2,"both":3
    },"setSwing")
    b.add_enum("swing_v",{"off":0,"vert":1,"horiz":2,"both":3},"setSwing")
    b.add_enum("swing_h",{"off":0,"vert":1,"horiz":2,"both":3},"setSwing")
    b.add_range("timer",0,720,"minutes","setTimer")
    # Swing positions
    for k,v in [("off",0),("vert",1),("horiz",2),("both",3)]:
        b.swing_v(k,v)
    # Special short commands
    b.special("turn_off","Tắt nguồn",cmd_code=0x02,value="0x02")
    b.special("turn_on","Bật nguồn",cmd_code=0x01,value="0x01")
    b.special("stay_on","Giữ nguyên",cmd_code=0x00,value="0x00")
    b.special("econo","Tiết kiệm",cmd_code=0x09,value="0x09")
    b.special("powerful","Powerful",cmd_code=0x39,value="0x39")
    b.special("step_vert","Bước gió dọc",cmd_code=0x6C,value="0x6C")
    b.special("toggle_swing_v","Đảo gió dọc toggle",cmd_code=0x6D,value="0x6D")
    b.special("step_horiz","Bước gió ngang",cmd_code=0x79,value="0x79")
    b.special("toggle_swing_h","Đảo gió ngang toggle",cmd_code=0x7A,value="0x7A")
    b.gen_commands(); b.save("fujitsu_ac")

if __name__ == "__main__":
    generate()
