"""Neoclima AC generator — state-based, 104-bit."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from common import PresetBuilder

def generate():
    b = PresetBuilder("NEOCLIMA", "state", ["Neoclima"], 104)
    b.modes({"auto":0,"cool":1,"dry":2,"fan":3,"heat":4})
    b.fans({"auto":0,"high":1,"med":2,"low":3})
    b.temp(16, 32)
    b.add_bool("power","setPower")
    b.add_bool("sleep","setSleep"); b.add_bool("turbo","setTurbo")
    b.add_bool("econo","setEcono"); b.add_bool("fresh","setFresh")
    b.add_bool("hold","setHold"); b.add_bool("ion","setIon")
    b.add_bool("light","setLight"); b.add_bool("8cheat","set8CHeat")
    b.add_bool("eye","setEye"); b.add_bool("follow","setFollow")
    b.add_bool("fahrenheit","setUseFahrenheit")
    b.add_enum("swing_v",{"on":1,"off":2},"setSwingV")
    b.add_bool("swing_h","setSwingH")
    b.add_enum("button",{
        "power":0x00,"mode":0x01,"temp_up":0x02,"temp_down":0x03,
        "swing":0x04,"fan":0x05,"airflow":0x07,"hold":0x08,
        "sleep":0x09,"turbo":0x0A,"light":0x0B,"econo":0x0D,
        "eye":0x0E,"follow":0x13,"ion":0x14,"fresh":0x15,
        "8cheat":0x1D,"temp_unit":0x1E
    },"setButton")
    b.swing_v("on",1); b.swing_v("off",2)
    # Special button commands
    for k,v,lbl in [
        ("btn_power",0x00,"Nút Nguồn"),("btn_mode",0x01,"Nút Chế độ"),
        ("btn_temp_up",0x02,"Nút Tăng nhiệt"),("btn_temp_down",0x03,"Nút Giảm nhiệt"),
        ("btn_swing",0x04,"Nút Đảo gió"),("btn_fan",0x05,"Nút Quạt"),
        ("btn_airflow",0x07,"Nút Luồng gió"),("btn_hold",0x08,"Nút Giữ"),
        ("btn_sleep",0x09,"Nút Ngủ"),("btn_turbo",0x0A,"Nút Turbo"),
        ("btn_light",0x0B,"Nút Đèn"),("btn_econo",0x0D,"Nút Tiết kiệm"),
        ("btn_eye",0x0E,"Nút Eye"),("btn_follow",0x13,"Nút Follow"),
        ("btn_ion",0x14,"Nút Ion"),("btn_fresh",0x15,"Nút Fresh"),
        ("btn_8cheat",0x1D,"Nút Sưởi 8°C"),("btn_temp_unit",0x1E,"Nút °C/°F"),
    ]:
        b.special(k, lbl, button_code=v)
    b.gen_commands(); b.save("neoclima")

if __name__ == "__main__":
    generate()
