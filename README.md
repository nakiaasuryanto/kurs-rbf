# Prediksi Kurs Jual USD/IDR dengan Radial Basis Function (RBF)

Tugas Akhir Jaringan Syaraf Tiruan
S-1 Matematika, Fakultas Sains dan Teknologi
Universitas Airlangga

**Disusun oleh:**
- Nakia Aura Suryanto (181231033)
- Dini Naily Farchati (181231062)

## Deskripsi

Program ini memprediksi kurs jual dolar Amerika Serikat (USD) terhadap rupiah menggunakan jaringan syaraf tiruan Radial Basis Function (RBF). Data diambil langsung dari API resmi Bank Indonesia untuk periode 12 Oktober 2023 - 12 Oktober 2026 (714 data hari kerja).

## Struktur Project

```
kurs-rbf/
├── backend/           # Python Flask API
│   ├── app.py         # Flask server
│   ├── ambil_data.py  # Fetch data dari API BI
│   ├── matriks.py     # Operasi matriks
│   ├── pacf.py        # Partial Autocorrelation Function
│   ├── rbf.py         # K-Means, Gaussian, least squares
│   ├── evaluasi.py    # MAPE, RMSE, MAE
│   ├── proses.py      # Alur lengkap Bab III
│   └── cek_manual.py  # Verifikasi dengan Bab IV 4.1
├── frontend/          # Astro
│   ├── src/
│   │   ├── layouts/
│   │   └── pages/
│   └── public/
└── README.md
```

## Cara Menjalankan (Development)

### 1. Backend

```bash
cd backend
pip install -r requirements.txt
python3 app.py
```

Server akan berjalan di `http://127.0.0.1:8000`

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend akan berjalan di `http://localhost:4321`

## API Endpoints

| Method | Endpoint | Deskripsi |
|--------|----------|-----------|
| GET | `/api/status` | Cek status server |
| GET | `/api/data?sumber=penelitian` | Ambil data kurs |
| GET | `/api/kurs-terkini` | Kurs hari ini dari API BI |
| POST | `/api/latih` | Jalankan pelatihan |
| GET | `/api/hasil` | Ambil hasil terakhir |
| GET | `/api/cek-manual` | Hasil verifikasi Bab IV 4.1 |

## Algoritma

### Alur Proses (Bab III)
1. Ambil data dari API Bank Indonesia
2. Differencing (d_t = y_t - y_{t-1})
3. Pembagian data 60/20/20 (427/143/143)
4. Grid search p = 1...7
5. Normalisasi min-max
6. Sliding window
7. K-Means clustering (pusat awal = k pola pertama)
8. Pelatihan RBF untuk semua (p, k)
9. Validasi dan pemilihan model terbaik
10. Pengujian
11. Peramalan 5 hari kerja

### Implementasi
- **K-Means**: Pusat awal = pola ke-1 sampai ke-k (bukan random)
- **Tie-breaking**: Jarak sama → pilih cluster indeks terkecil
- **Grid search**: p = 1...7, k = 2...15
- **Cluster kosong**: Skip kombinasi (p, k) tersebut

## Hasil

Model terbaik:
- **p = 5** (5 input)
- **k = 3** (3 neuron tersembunyi)
- **Pola training**: 422
- **K-Means konvergen**: iterasi ke-15
- **MAPE Validasi**: 0.1836%
- **Kategori**: Sangat Baik

## Deployment

Project ini kompatibel dengan Naxxway (self-hosted deployment platform):
- Backend Flask membaca PORT dari environment variable
- Frontend menggunakan relative path `/api/*` untuk production
- Nginx proxy `/api` → backend

## Catatan

- Semua perhitungan menggunakan standard library Python (tanpa numpy/pandas/scipy)
- Data diambil real-time dari API resmi Bank Indonesia
- Hasil sesuai dengan perhitungan manual Bab IV 4.1
