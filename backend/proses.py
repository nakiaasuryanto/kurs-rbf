"""
Modul proses utama: implementasi lengkap alur Bab III.
"""

import os
import json
import csv
from datetime import datetime, timedelta

from ambil_data import muat_data_penelitian, validasi_data, baca_excel_lampiran, ambil_dari_api_bi, ambil_dari_api_bi_resmi
from pacf import analisis_pacf
from rbf import latih_rbf, prediksi_rbf
from evaluasi import evaluasi_lengkap


# Path default (untuk PythonAnywhere: /home/username/kurs-rbf/)
DIR_SAAT_INI = os.path.dirname(os.path.abspath(__file__))
DIR_DATA = os.path.join(DIR_SAAT_INI, 'data')
DIR_HASIL = os.path.join(DIR_DATA, 'hasil')
PATH_EXCEL = os.path.join(DIR_DATA, 'Lampiran2.xlsx')  # fallback, tidak dipakai
PATH_CSV_CACHE = os.path.join(DIR_DATA, 'kurs_jual_usd.csv')


def differencing(kurs_list):
    """
    Langkah 3a: Hitung selisih d_t = y_t - y_(t-1)

    Args:
        kurs_list: list nilai kurs

    Returns:
        list selisih (713 elemen dari 714 kurs)
    """
    selisih = []
    for t in range(1, len(kurs_list)):
        d = kurs_list[t] - kurs_list[t - 1]
        selisih.append(d)
    return selisih


def bagi_data(selisih, proporsi_latih=0.6, proporsi_validasi=0.2):
    """
    Langkah 3b: Bagi data berurutan tanpa acak.
    Untuk 713 selisih: 427 latih, 143 validasi, 143 uji (sesuai makalah).

    Returns:
        dict dengan 'latih', 'validasi', 'uji' dan indeksnya
    """
    n = len(selisih)

    # Pembagian eksplisit sesuai makalah untuk 713 data
    if n == 713:
        n_latih = 427
        n_validasi = 143
        n_uji = 143
    else:
        # Untuk data lain, gunakan proporsi
        n_latih = int(n * proporsi_latih)
        n_validasi = int(n * proporsi_validasi)
        n_uji = n - n_latih - n_validasi

    return {
        'latih': selisih[:n_latih],
        'validasi': selisih[n_latih:n_latih + n_validasi],
        'uji': selisih[n_latih + n_validasi:],
        'n_latih': n_latih,
        'n_validasi': n_validasi,
        'n_uji': n_uji,
        'idx_latih': (0, n_latih),
        'idx_validasi': (n_latih, n_latih + n_validasi),
        'idx_uji': (n_latih + n_validasi, n)
    }


def normalisasi_minmax(data, d_min=None, d_max=None):
    """
    Langkah 3d: Normalisasi min-max ke rentang [0, 1].

    Args:
        data: list nilai
        d_min, d_max: nilai min-max (dari data latih). Jika None, hitung dari data.

    Returns:
        dict dengan 'data_norm', 'd_min', 'd_max'
    """
    if d_min is None:
        d_min = min(data)
    if d_max is None:
        d_max = max(data)

    rentang = d_max - d_min
    if rentang == 0:
        data_norm = [0.5] * len(data)
    else:
        data_norm = [(x - d_min) / rentang for x in data]

    return {
        'data_norm': data_norm,
        'd_min': d_min,
        'd_max': d_max
    }


def denormalisasi(nilai_norm, d_min, d_max):
    """
    Mengembalikan nilai ternormalisasi ke skala asli.
    """
    return nilai_norm * (d_max - d_min) + d_min


def buat_pola_sliding_window(data_norm, p):
    """
    Langkah 3e: Membentuk pola input-target dengan sliding window.

    Returns:
        dict dengan 'input' (list of list) dan 'target' (list)
    """
    pola_input = []
    target = []

    for t in range(p, len(data_norm)):
        # Input: p nilai sebelumnya
        x = data_norm[t - p:t]
        # Target: nilai saat ini
        y = data_norm[t]
        pola_input.append(x)
        target.append(y)

    return {'input': pola_input, 'target': target}


def buat_pola_validasi_uji(data_norm, data_sebelum, p):
    """
    Membuat pola untuk validasi/uji dengan p data terakhir dari bagian sebelumnya.

    Args:
        data_norm: data validasi/uji yang sudah dinormalisasi
        data_sebelum: p data terakhir dari bagian sebelumnya (sudah dinormalisasi)
        p: jumlah input

    Returns:
        dict dengan 'input' dan 'target'
    """
    # Gabungkan data sebelumnya dengan data saat ini
    gabungan = data_sebelum[-p:] + data_norm

    pola_input = []
    target = []

    for t in range(p, len(gabungan)):
        x = gabungan[t - p:t]
        y = gabungan[t]
        pola_input.append(x)
        target.append(y)

    return {'input': pola_input, 'target': target}


def validasi_model(model, pola_input, selisih_aktual, kurs_sebelum, d_min, d_max):
    """
    Langkah 6: Validasi model dengan data validasi/uji.

    Args:
        model: dict hasil latih_rbf
        pola_input: list pola input
        selisih_aktual: list selisih aktual (tidak dinormalisasi)
        kurs_sebelum: list kurs hari sebelumnya untuk setiap pola
        d_min, d_max: parameter normalisasi

    Returns:
        dict dengan prediksi dan metrik
    """
    prediksi_norm = []
    prediksi_selisih = []
    prediksi_kurs = []

    for i, x in enumerate(pola_input):
        # Prediksi selisih ternormalisasi
        d_pred_norm = prediksi_rbf(x, model['pusat'], model['sigma'], model['bobot'])
        prediksi_norm.append(d_pred_norm)

        # Denormalisasi dan bulatkan ke 2 desimal
        d_pred = denormalisasi(d_pred_norm, d_min, d_max)
        d_pred = round(d_pred, 2)
        prediksi_selisih.append(d_pred)

        # Kembalikan ke kurs
        y_pred = kurs_sebelum[i] + d_pred
        y_pred = round(y_pred, 2)
        prediksi_kurs.append(y_pred)

    # Hitung kurs aktual
    kurs_aktual = [kurs_sebelum[i] + selisih_aktual[i] for i in range(len(selisih_aktual))]

    # Evaluasi
    metrik = evaluasi_lengkap(kurs_aktual, prediksi_kurs)

    return {
        'prediksi_norm': prediksi_norm,
        'prediksi_selisih': prediksi_selisih,
        'prediksi_kurs': prediksi_kurs,
        'kurs_aktual': kurs_aktual,
        'metrik': metrik
    }


def ramal_5_hari(model, selisih_terakhir_p, kurs_terakhir, d_min, d_max, p):
    """
    Langkah 8: Meramalkan 5 hari kerja ke depan secara berantai.

    Args:
        model: model terbaik
        selisih_terakhir_p: p selisih terakhir (sudah dinormalisasi)
        kurs_terakhir: kurs pada hari terakhir (y_T)
        d_min, d_max: parameter normalisasi
        p: jumlah input

    Returns:
        list of dict dengan prediksi 5 hari
    """
    # Input awal
    jendela = selisih_terakhir_p[-p:]
    kurs_sekarang = kurs_terakhir

    hasil = []
    for h in range(1, 6):
        # Prediksi
        d_pred_norm = prediksi_rbf(jendela, model['pusat'], model['sigma'], model['bobot'])

        # Denormalisasi dan bulatkan
        d_pred = denormalisasi(d_pred_norm, d_min, d_max)
        d_pred = round(d_pred, 2)

        # Kurs prediksi
        kurs_pred = kurs_sekarang + d_pred
        kurs_pred = round(kurs_pred, 2)

        hasil.append({
            'h': h,
            'selisih_pred_norm': d_pred_norm,
            'selisih_pred': d_pred,
            'kurs_pred': kurs_pred
        })

        # Update jendela (geser dan masukkan prediksi baru)
        jendela = jendela[1:] + [d_pred_norm]
        kurs_sekarang = kurs_pred

    return hasil


def tentukan_tanggal_ramalan(tanggal_terakhir, jumlah=5):
    """
    Menentukan tanggal untuk ramalan (lewati weekend).
    """
    hasil = []
    tanggal = tanggal_terakhir
    while len(hasil) < jumlah:
        tanggal = tanggal + timedelta(days=1)
        # 0 = Senin, 5 = Sabtu, 6 = Minggu
        if tanggal.weekday() < 5:
            hasil.append(tanggal)
    return hasil


def jalankan_proses_lengkap(k_batas=15, seed=42, tanggal_mulai=None, tanggal_akhir=None, use_api=False, mata_uang='USD', fixed_p=None, fixed_k=None, hanya_hari_kerja=False, use_api_bi_resmi=False):
    """
    Menjalankan seluruh proses Bab III.

    Args:
        k_batas: batas maksimum k
        seed: random seed
        tanggal_mulai: string "YYYY-MM-DD" untuk filter data (opsional)
        tanggal_akhir: string "YYYY-MM-DD" untuk filter data (opsional)
        use_api: boolean untuk menggunakan API eksternal
        mata_uang: kode mata uang (USD, EUR, dll)
        fixed_p: nilai p tetap (jika None, akan dicari via PACF)
        fixed_k: nilai k tetap (jika None, akan dicari dari 2 sampai k_batas)

    Returns:
        dict dengan semua hasil
    """
    print("=== Memuat data ===")

    if use_api_bi_resmi and tanggal_mulai and tanggal_akhir:
        # Ambil data dari API resmi Bank Indonesia (hanya hari kerja)
        data = ambil_dari_api_bi_resmi(tanggal_mulai, tanggal_akhir, mata_uang)

        if data is None or len(data) == 0:
            raise Exception(f"Gagal mengambil data dari API BI resmi untuk {mata_uang}")
    elif use_api and tanggal_mulai and tanggal_akhir:
        # Ambil data dari API eksternal (apiindonesia.id)
        print(f"Mengambil data dari API: {mata_uang}/IDR, {tanggal_mulai} s/d {tanggal_akhir}")
        data = ambil_dari_api_bi(tanggal_mulai, tanggal_akhir, mata_uang)

        if data is None or len(data) == 0:
            raise Exception(f"Gagal mengambil data dari API untuk {mata_uang}")

        # Filter hanya hari kerja (Senin-Jumat) jika diminta
        if hanya_hari_kerja:
            data = [d for d in data if d['tanggal'].weekday() < 5]  # 0-4 = Sen-Jum
            print(f"Setelah filter hari kerja: {len(data)} data")
    else:
        # Muat data dari CSV lokal
        data = muat_data_penelitian(PATH_EXCEL, PATH_CSV_CACHE)

        # Filter berdasarkan tanggal jika diberikan
        if tanggal_mulai and tanggal_akhir:
            print(f"Filter data: {tanggal_mulai} s/d {tanggal_akhir}")
            start = datetime.strptime(tanggal_mulai, '%Y-%m-%d')
            end = datetime.strptime(tanggal_akhir, '%Y-%m-%d')
            data = [d for d in data if start <= d['tanggal'] <= end]

    validasi = validasi_data(data)
    print(f"Jumlah data: {validasi['jumlah']}")
    print(f"Validasi: {'OK' if validasi['semua_valid'] else 'GAGAL'}")

    # Ekstrak kurs
    kurs = [d['kurs_jual'] for d in data]
    tanggal = [d['tanggal'] for d in data]

    # Langkah 3a: Differencing
    print("\n=== Differencing ===")
    selisih = differencing(kurs)
    print(f"Jumlah selisih: {len(selisih)}")

    # Langkah 3b: Pembagian data
    print("\n=== Pembagian data ===")
    pembagian = bagi_data(selisih)
    print(f"Latih: {pembagian['n_latih']}, Validasi: {pembagian['n_validasi']}, Uji: {pembagian['n_uji']}")

    # Langkah 3c: PACF
    print("\n=== Analisis PACF ===")
    hasil_pacf = analisis_pacf(pembagian['latih'], lag_maks=20)
    print(f"Batas signifikansi: ±{hasil_pacf['batas']:.6f}")
    print(f"Lag signifikan: {hasil_pacf['lag_signifikan']}")

    # Gunakan fixed_p jika diberikan, otherwise pakai kandidat dari PACF
    if fixed_p is not None:
        kandidat_p = [fixed_p]
        print(f"Menggunakan p tetap: {fixed_p}")
    else:
        kandidat_p = hasil_pacf['kandidat_p']
        print(f"Kandidat p: {kandidat_p}")

    # Langkah 3d: Normalisasi (hanya dari data latih)
    print("\n=== Normalisasi ===")
    norm_latih = normalisasi_minmax(pembagian['latih'])
    d_min = norm_latih['d_min']
    d_max = norm_latih['d_max']
    print(f"d_min: {d_min:.2f}, d_max: {d_max:.2f}")

    # Normalisasi validasi dan uji dengan parameter yang sama
    norm_validasi = normalisasi_minmax(pembagian['validasi'], d_min, d_max)
    norm_uji = normalisasi_minmax(pembagian['uji'], d_min, d_max)

    # Langkah 5-6: Pelatihan dan validasi untuk semua (p, k)
    print("\n=== Pelatihan dan validasi ===")
    hasil_semua = []
    model_terbaik = None
    mape_terbaik = float('inf')
    k_maks_per_p = {}

    # Tentukan range k
    if fixed_k is not None:
        k_range = [fixed_k]
        print(f"Menggunakan k tetap: {fixed_k}")
    else:
        k_range = list(range(2, k_batas + 1))

    for p in kandidat_p:
        print(f"\np = {p}:")

        # Buat pola latih
        pola_latih = buat_pola_sliding_window(norm_latih['data_norm'], p)

        # Buat pola validasi (p data terakhir dari latih + validasi)
        pola_validasi = buat_pola_validasi_uji(
            norm_validasi['data_norm'],
            norm_latih['data_norm'],
            p
        )

        # Kurs sebelumnya untuk validasi
        idx_mulai_validasi = pembagian['idx_validasi'][0] + 1  # +1 karena differencing
        kurs_sebelum_validasi = kurs[idx_mulai_validasi:idx_mulai_validasi + len(pola_validasi['target'])]

        k_berhasil_terakhir = 1

        for k in k_range:
            # Latih
            model = latih_rbf(pola_latih['input'], pola_latih['target'], k, seed=seed)

            if not model['berhasil']:
                print(f"  k={k}: {model['pesan']}")
                break

            k_berhasil_terakhir = k

            # Validasi
            hasil_val = validasi_model(
                model,
                pola_validasi['input'],
                pembagian['validasi'],
                kurs_sebelum_validasi,
                d_min, d_max
            )

            hasil_semua.append({
                'p': p,
                'k': k,
                'mape_validasi': hasil_val['metrik']['mape'],
                'rmse_validasi': hasil_val['metrik']['rmse'],
                'mae_validasi': hasil_val['metrik']['mae'],
                'model': model
            })

            print(f"  k={k}: MAPE={hasil_val['metrik']['mape']:.4f}%")

            # Cek terbaik
            if hasil_val['metrik']['mape'] < mape_terbaik:
                mape_terbaik = hasil_val['metrik']['mape']
                model_terbaik = {
                    'p': p,
                    'k': k,
                    'model': model,
                    'metrik_validasi': hasil_val['metrik']
                }

        k_maks_per_p[p] = k_berhasil_terakhir

    print(f"\n=== Model terbaik ===")
    print(f"p={model_terbaik['p']}, k={model_terbaik['k']}")
    print(f"MAPE validasi: {model_terbaik['metrik_validasi']['mape']:.4f}%")

    # Langkah 7: Pengujian
    print("\n=== Pengujian ===")
    p_terbaik = model_terbaik['p']

    # Buat pola uji (p data terakhir dari validasi + uji)
    pola_uji = buat_pola_validasi_uji(
        norm_uji['data_norm'],
        norm_validasi['data_norm'],
        p_terbaik
    )

    # Kurs sebelumnya untuk uji
    idx_mulai_uji = pembagian['idx_uji'][0] + 1
    kurs_sebelum_uji = kurs[idx_mulai_uji:idx_mulai_uji + len(pola_uji['target'])]

    hasil_uji = validasi_model(
        model_terbaik['model'],
        pola_uji['input'],
        pembagian['uji'],
        kurs_sebelum_uji,
        d_min, d_max
    )

    print(f"MAPE: {hasil_uji['metrik']['mape']:.4f}%")
    print(f"RMSE: Rp{hasil_uji['metrik']['rmse']:.2f}")
    print(f"MAE: Rp{hasil_uji['metrik']['mae']:.2f}")
    print(f"Akurasi: {hasil_uji['metrik']['akurasi']:.4f}%")
    print(f"Kategori: {hasil_uji['metrik']['kategori']}")

    # Langkah 8: Peramalan 5 hari
    print("\n=== Peramalan 5 hari kerja ===")

    # p selisih terakhir, dinormalisasi
    selisih_terakhir = selisih[-p_terbaik:]
    selisih_terakhir_norm = [(s - d_min) / (d_max - d_min) for s in selisih_terakhir]

    ramalan = ramal_5_hari(
        model_terbaik['model'],
        selisih_terakhir_norm,
        kurs[-1],
        d_min, d_max,
        p_terbaik
    )

    # Tentukan tanggal
    tanggal_ramalan = tentukan_tanggal_ramalan(tanggal[-1])
    for i, r in enumerate(ramalan):
        r['tanggal'] = tanggal_ramalan[i].strftime('%d/%m/%Y')
        print(f"h={r['h']} ({r['tanggal']}): Rp{r['kurs_pred']:,.2f}")

    # Susun hasil
    hasil_lengkap = {
        'validasi_data': validasi,
        'differencing': {
            'jumlah_kurs': len(kurs),
            'jumlah_selisih': len(selisih)
        },
        'pembagian': {
            'n_latih': pembagian['n_latih'],
            'n_validasi': pembagian['n_validasi'],
            'n_uji': pembagian['n_uji']
        },
        'pacf': {
            'batas': hasil_pacf['batas'],
            'nilai': hasil_pacf['pacf_values'],
            'lag_signifikan': hasil_pacf['lag_signifikan'],
            'kandidat_p': hasil_pacf['kandidat_p']
        },
        'normalisasi': {
            'd_min': d_min,
            'd_max': d_max
        },
        'hasil_semua_pk': [
            {
                'p': h['p'],
                'k': h['k'],
                'mape': h['mape_validasi'],
                'rmse': h['rmse_validasi'],
                'mae': h['mae_validasi']
            }
            for h in hasil_semua
        ],
        'k_maks_per_p': k_maks_per_p,
        'model_terbaik': {
            'p': model_terbaik['p'],
            'k': model_terbaik['k'],
            'pusat': model_terbaik['model']['pusat'],
            'sigma': model_terbaik['model']['sigma'],
            'dmax': model_terbaik['model']['dmax'],
            'bobot': model_terbaik['model']['bobot'],
            'mape_validasi': model_terbaik['metrik_validasi']['mape'],
            'rmse_validasi': model_terbaik['metrik_validasi']['rmse'],
            'mae_validasi': model_terbaik['metrik_validasi']['mae']
        },
        'hasil_uji': {
            'mape': hasil_uji['metrik']['mape'],
            'rmse': hasil_uji['metrik']['rmse'],
            'mae': hasil_uji['metrik']['mae'],
            'akurasi': hasil_uji['metrik']['akurasi'],
            'kategori': hasil_uji['metrik']['kategori'],
            'prediksi': [
                {
                    'tanggal': tanggal[idx_mulai_uji + i].strftime('%Y-%m-%d'),
                    'kurs_aktual': hasil_uji['kurs_aktual'][i],
                    'kurs_prediksi': hasil_uji['prediksi_kurs'][i],
                    'selisih_prediksi': hasil_uji['prediksi_selisih'][i]
                }
                for i in range(len(hasil_uji['kurs_aktual']))
            ]
        },
        'ramalan': ramalan,
        'kurs_historis': [
            {'tanggal': tanggal[i].strftime('%Y-%m-%d'), 'kurs': kurs[i]}
            for i in range(len(kurs))
        ]
    }

    return hasil_lengkap


def simpan_hasil(hasil, dir_output=DIR_HASIL):
    """
    Menyimpan hasil ke file JSON dan CSV.
    """
    os.makedirs(dir_output, exist_ok=True)

    # JSON lengkap
    with open(os.path.join(dir_output, 'hasil_lengkap.json'), 'w', encoding='utf-8') as f:
        json.dump(hasil, f, indent=2, ensure_ascii=False)

    # PACF CSV
    with open(os.path.join(dir_output, 'pacf.csv'), 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['lag', 'nilai', 'batas', 'signifikan'])
        batas = hasil['pacf']['batas']
        for i, nilai in enumerate(hasil['pacf']['nilai']):
            lag = i + 1
            signifikan = 'Ya' if abs(nilai) > batas else 'Tidak'
            writer.writerow([lag, f"{nilai:.6f}", f"±{batas:.6f}", signifikan])

    # Hasil validasi semua (p, k)
    with open(os.path.join(dir_output, 'hasil_validasi.csv'), 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['p', 'k', 'MAPE (%)', 'RMSE (Rp)', 'MAE (Rp)'])
        for h in hasil['hasil_semua_pk']:
            writer.writerow([h['p'], h['k'], f"{h['mape']:.4f}", f"{h['rmse']:.2f}", f"{h['mae']:.2f}"])

    # Ramalan
    with open(os.path.join(dir_output, 'ramalan.csv'), 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['h', 'tanggal', 'selisih_pred', 'kurs_pred'])
        for r in hasil['ramalan']:
            writer.writerow([r['h'], r['tanggal'], f"{r['selisih_pred']:.2f}", f"{r['kurs_pred']:.2f}"])

    print(f"\nHasil disimpan di: {dir_output}")


if __name__ == '__main__':
    hasil = jalankan_proses_lengkap()
    simpan_hasil(hasil)
