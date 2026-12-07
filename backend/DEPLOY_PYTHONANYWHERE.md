# Deploy ke PythonAnywhere

## 1. Daftar & Login
- Buka https://www.pythonanywhere.com
- Klik "Start running Python online" → Sign up (gratis)
- Username akan jadi subdomain: `username.pythonanywhere.com`

## 2. Upload Files
1. Klik tab **Files**
2. Buat folder baru: `kurs-rbf`
3. Upload semua file dari folder `backend/`:
   - `app.py`
   - `proses.py`
   - `ambil_data.py`
   - `cek_manual.py`
   - `requirements.txt`
4. Upload folder `data/` dengan isinya (Lampiran 2.xlsx)
5. Upload folder `static/` jika ada

Struktur akhir:
```
/home/username/kurs-rbf/
├── app.py
├── proses.py
├── ambil_data.py
├── cek_manual.py
├── requirements.txt
└── data/
    └── Lampiran 2.xlsx
```

## 3. Install Flask
1. Klik tab **Consoles** → **Bash**
2. Jalankan:
```bash
cd ~/kurs-rbf
pip3 install --user flask
```

## 4. Setup Web App
1. Klik tab **Web**
2. Klik **Add a new web app**
3. Pilih **Flask** → Python 3.10
4. Set path ke: `/home/username/kurs-rbf/app.py`

## 5. Konfigurasi WSGI
1. Di halaman Web, klik link **WSGI configuration file**
2. Edit menjadi:
```python
import sys
path = '/home/username/kurs-rbf'
if path not in sys.path:
    sys.path.append(path)

from app import app as application
```
3. Save

## 6. Reload
- Klik tombol hijau **Reload** di halaman Web

## 7. Test
- Buka: `https://username.pythonanywhere.com/api/status`
- Harus muncul: `{"status": "ok", "message": "Server RBF berjalan"}`

## 8. Update Frontend
Di file `frontend/src/pages/prediksi.astro` dan `index.astro`, ganti URL API:
```javascript
const API_URL = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
  ? 'http://127.0.0.1:8000'
  : 'https://username.pythonanywhere.com';
```

## Catatan
- Free tier: 1 web app, subdomain pythonanywhere.com
- API key untuk apiindonesia.id perlu disimpan di `/home/username/.apiindonesia_key`
- Jika error, cek **Error log** di halaman Web
