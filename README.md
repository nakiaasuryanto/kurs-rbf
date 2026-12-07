# Prediksi Kurs Jual USD/IDR dengan Radial Basis Function (RBF)

Tugas Akhir Jaringan Syaraf Tiruan
S-1 Matematika, Fakultas Sains dan Teknologi
Universitas Airlangga

**Disusun oleh:**
- Nakia Aura Suryanto (181231033)
- Dini Naily Farchati (181231062)

## Deskripsi

Program ini memprediksi kurs jual dolar Amerika Serikat (USD) terhadap rupiah menggunakan jaringan syaraf tiruan Radial Basis Function (RBF). Data yang digunakan adalah Kurs Transaksi Bank Indonesia periode 12 Oktober 2023 - 12 Oktober 2026 (714 data harian).

## Persyaratan

- Python 3.10+
- Node.js 18+ atau Bun 1.0+

## Struktur Project

```
kurs-rbf/
├── backend/           # Python (standard library only)
│   ├── ambil_data.py  # Membaca data dari Excel/API BI
│   ├── matriks.py     # Operasi matriks (transpose, invers, dll)
│   ├── pacf.py        # Partial Autocorrelation Function
│   ├── rbf.py         # K-Means, Gaussian, least squares
│   ├── evaluasi.py    # MAPE, RMSE, MAE
│   ├── proses.py      # Alur lengkap Bab III
│   ├── cek_manual.py  # Verifikasi dengan Bab IV 4.1
│   └── server.py      # HTTP server dengan JSON + CORS
├── frontend/          # Astro
│   ├── src/
│   │   ├── layouts/
│   │   ├── pages/
│   │   └── styles/
│   └── public/
├── data/              # Cache data dan hasil
│   ├── kurs_jual_usd.csv
│   └── hasil/
├── JST_Kurs Transaksi USD_4 thn.xlsx  # Lampiran 2
└── README.md
```

## Cara Menjalankan

### 1. Backend (Python)

```bash
cd kurs-rbf/backend

# Verifikasi perhitungan manual (Bab IV 4.1)
python3 cek_manual.py

# Jalankan proses lengkap
python3 proses.py

# Jalankan server API
python3 server.py
```

Server akan berjalan di `http://127.0.0.1:8000`

### 2. Frontend (Astro)

```bash
cd kurs-rbf/frontend

# Install dependencies
npm install
# atau dengan bun
bun install

# Jalankan development server
npm run dev
# atau
bun run dev
```

Frontend akan berjalan di `http://localhost:3000`

## API Endpoints

| Method | Endpoint | Deskripsi |
|--------|----------|-----------|
| GET | `/api/status` | Cek status server |
| GET | `/api/data?sumber=penelitian` | Ambil data kurs |
| POST | `/api/latih` | Jalankan pelatihan |
| GET | `/api/hasil` | Ambil hasil terakhir |
| GET | `/api/cek-manual` | Hasil verifikasi Bab IV 4.1 |

## Penjelasan File Python

### `matriks.py`
Operasi matriks yang ditulis sendiri tanpa numpy:
- `transpose()` - Transpose matriks
- `kali_matriks()` - Perkalian matriks
- `invers_gauss_jordan()` - Invers dengan eliminasi Gauss-Jordan + pivot parsial
- `jarak_euclid()` - Jarak Euclidean

### `pacf.py`
Menghitung Partial Autocorrelation Function dengan algoritma Durbin-Levinson:
- `hitung_pacf_durbin_levinson()` - PACF lag 1 sampai lag_maks
- `cari_lag_signifikan()` - Lag di luar batas ±1.96/√n

### `rbf.py`
Implementasi jaringan RBF:
- `kmeans()` - Algoritma K-Means untuk menentukan pusat
- `hitung_dmax()` - Jarak maksimum antar pusat
- `hitung_sigma()` - Lebar fungsi Gaussian (σ = D_max/√(2k))
- `fungsi_gaussian()` - Aktivasi φ(x) = exp(-‖x-c‖²/2σ²)
- `hitung_bobot_least_squares()` - w = (ΦᵀΦ)⁻¹Φᵀy
- `latih_rbf()` - Pelatihan lengkap untuk satu kombinasi (p, k)

### `evaluasi.py`
Metrik evaluasi:
- `hitung_mape()` - Mean Absolute Percentage Error
- `hitung_rmse()` - Root Mean Squared Error
- `hitung_mae()` - Mean Absolute Error
- `kategori_mape()` - Kategori Lewis (1982)

### `proses.py`
Alur lengkap Bab III:
1. Differencing (d_t = y_t - y_{t-1})
2. Pembagian data 60/20/20
3. PACF untuk menentukan kandidat p
4. Normalisasi min-max
5. Sliding window
6. Pelatihan untuk semua (p, k)
7. Validasi dan pemilihan model terbaik
8. Pengujian
9. Peramalan 5 hari kerja

### `cek_manual.py`
Verifikasi dengan perhitungan manual Bab IV 4.1:
- 21 data pertama
- p = 2, k = 2
- Pusat awal = pola 1 dan pola 2

## Hasil

Model terbaik yang ditemukan:
- **p = 5** (5 input)
- **k = 6** (6 neuron tersembunyi)
- **MAPE Validasi**: 0.1823%
- **MAPE Uji**: 0.2540%
- **Akurasi**: 99.75%
- **Kategori**: Sangat Baik

## Catatan

- Semua perhitungan menggunakan standard library Python tanpa numpy/pandas/scipy
- API Bank Indonesia sering tidak bisa diakses, sehingga program menggunakan file Excel Lampiran 2 sebagai cadangan
- Hasil program sesuai dengan perhitungan manual Bab IV 4.1
