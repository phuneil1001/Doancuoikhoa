# SmartIR Backend (One codebase: local + AWS)

Folder `Backend` duoc dung lam backend duy nhat.
Ban co the chay local hoac deploy AWS tu cung mot code.

## 1) Cai dat

```bash
pip install -r requirements.txt
```

## 2) Bien moi truong chinh

- `DB_PATH` (mac dinh: `smartir.db`)
- `OFFLINE_SECS` (mac dinh: `30`)
- `AUTO_INIT_DB` (mac dinh: `1`)
- `AUTO_START_MQTT` (mac dinh: `1`)
- `AUTO_BOOTSTRAP` (mac dinh: `1`)
- `HOST` (mac dinh: `0.0.0.0`), `PORT` (mac dinh: `5000`), `FLASK_DEBUG` (mac dinh: `0`)
- `MQTT_HOST`, `MQTT_PORT`, `MQTT_USER`, `MQTT_PASS`, `MQTT_TLS_INSECURE`

Copy `Backend/.env.example` thanh `.env` (hoac set env truc tiep) roi dien MQTT credentials that.

## 3) Chay local

```powershell
cd C:\Users\phupr\Desktop\Project1_full\Backend
python app.py
```

Mac dinh se:
- init DB (`AUTO_INIT_DB=1`)
- start MQTT subscriber (`AUTO_START_MQTT=1`)

Server: `http://<your-ip>:5000`

## 4) Deploy AWS (EC2 Amazon Linux)

Upload folder `Backend` len EC2, sau do:

```bash
cd /home/ec2-user/Backend
chmod +x deploy/aws/setup.sh
./deploy/aws/setup.sh
```

Sau khi setup:

1. Sua path + MQTT credentials trong `deploy/aws/smartir_backend.service`
2. Copy service + nginx config:

```bash
sudo cp deploy/aws/smartir_backend.service /etc/systemd/system/smartir_backend.service
sudo cp deploy/aws/smartir_backend.conf /etc/nginx/conf.d/smartir_backend.conf
```

3. Enable service + reload nginx:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now smartir_backend
sudo systemctl status smartir_backend
sudo nginx -t
sudo systemctl reload nginx
```

Neu gap 502 do SELinux:

```bash
sudo setsebool -P httpd_can_network_connect 1
```

### Update backend tu may local (bao gom `firmware_files`)

Script `deploy/aws/update_backend.ps1` se:
- copy source backend len EC2
- khong ghi de `smartir.db`
- restart service `smartir_backend`

Chay tu Windows PowerShell:

```powershell
cd C:\Users\phupr\Desktop\Project1_full\Backend
powershell -ExecutionPolicy Bypass -File .\deploy\aws\update_backend.ps1 `
  -Server 13.239.118.81 `
  -User ec2-user `
  -KeyPath "C:\path\to\your-key.pem"
```

## 5) Luu y khi chay Gunicorn

`app.py` da co `bootstrap()` nen khi chay `gunicorn app:app` se tu dong init DB + start MQTT neu cac bien `AUTO_*` dang bat.
De tranh duplicate MQTT, giu `gunicorn -w 1` (threads co the >1).

## 6) REST API

Tat ca endpoint cu trong `app.py` van giu nguyen (send/learn/presets/devices/fullstate/ota...).
