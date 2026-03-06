import requests
import os
import subprocess
import sys

# ================== CẤU HÌNH ==================
FLASK_URL = "http://localhost:5000/api/ota/upload"
PLATFORMIO_PROJECT_DIR = r"C:\Users\phupr\Desktop\Project1\Firmware"
FIRMWARE_PATH = os.path.join(
    PLATFORMIO_PROJECT_DIR, ".pio", "build", "esp32dev", "firmware.bin"
)
VERSION = "1.0.1"  # Thay đổi version mỗi lần upload
# ==============================================

def build_firmware():
    """Build firmware bằng PlatformIO"""
    print("=" * 50)
    print("[STEP 1] Building firmware...")
    platformio_ini = os.path.join(PLATFORMIO_PROJECT_DIR, "platformio.ini")
    if not os.path.exists(platformio_ini):
        print(
            "[ERROR] Khong tim thay platformio.ini trong thu muc:\n"
            f"        {PLATFORMIO_PROJECT_DIR}"
        )
        return False

    result = subprocess.run(
        ["pio", "run"],
        cwd=PLATFORMIO_PROJECT_DIR,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"[ERROR] Build failed:\n{result.stderr}")
        return False
    print("[OK] Build thanh cong!")
    return True

def upload_firmware():
    """Upload firmware lên Flask server"""
    print("=" * 50)
    print("[STEP 2] Uploading firmware...")
    
    if not os.path.exists(FIRMWARE_PATH):
        print(f"[ERROR] File not found: {FIRMWARE_PATH}")
        print("Hay chay 'pio run' truoc!")
        return False
    
    file_size = os.path.getsize(FIRMWARE_PATH)
    print(f"[INFO] File: {FIRMWARE_PATH}")
    print(f"[INFO] Size: {file_size} bytes")
    print(f"[INFO] Version: {VERSION}")
    
    with open(FIRMWARE_PATH, 'rb') as f:
        files = {'file': ('firmware.bin', f, 'application/octet-stream')}
        data = {'version': VERSION}
        
        try:
            response = requests.post(FLASK_URL, files=files, data=data, timeout=60)
        except requests.exceptions.ConnectionError:
            print("[ERROR] Khong ket noi duoc Flask server!")
            print("        Hay chay 'python app.py' trong thu muc Backend_local")
            return False
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n[SUCCESS] Upload thanh cong!")
        print(f"  - Filename: {result['filename']}")
        print(f"  - Version:  {result['version']}")
        print(f"  - Size:     {result['size']} bytes")
        print(f"  - MD5:      {result['md5']}")
        print(f"  - URL:      {result['download_url']}")
        return True
    else:
        print(f"[ERROR] Upload that bai: {response.text}")
        return False

if __name__ == "__main__":
    # Build trước rồi upload
    if "--skip-build" not in sys.argv:
        if not build_firmware():
            sys.exit(1)
    
    if not upload_firmware():
        sys.exit(1)
    
    print("\n" + "=" * 50)
    print("[DONE] San sang trigger OTA!")
