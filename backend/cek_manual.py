"""
Modul untuk memverifikasi perhitungan dengan Bab IV 4.1.
Menggunakan 21 data pertama, p=2, k=2, pusat awal = pola 1 dan pola 2.

Nilai yang harus cocok:
- d_min, d_max: -74.38, 107.53
- Pusat akhir c1, c2: (0.182343, 0.433758), (0.576700, 0.562194)
- D_max, σ, 2σ²: 0.414745, 0.207372, 0.086007
- w0, w1, w2: 0.484640, 0.370851, -0.158269
- Validasi MAPE, RMSE, MAE: 0.3064%, Rp63.95, Rp48.91
- Uji MAPE, RMSE, MAE, Akurasi: 0.6266%, Rp130.89, Rp98.33, 99.37%
- Ramalan h=1-5: 15698.25, 15702.06, 15748.98, 15760.64, 15754.87
"""

import os
import json
import math

# Import modul lokal
from matriks import jarak_euclid, jarak_euclid_kuadrat
from rbf import kmeans, hitung_dmax, hitung_sigma, fungsi_gaussian, hitung_aktivasi_semua, hitung_bobot_least_squares, prediksi_rbf
from evaluasi import hitung_mape, hitung_rmse, hitung_mae


def bandingkan(nama, hitung, diharapkan, toleransi=1e-4):
    """Membandingkan nilai hitung dengan yang diharapkan."""
    cocok = abs(hitung - diharapkan) < toleransi
    status = "✓" if cocok else "✗"
    print(f"  {status} {nama}: {hitung:.6f} (diharapkan {diharapkan:.6f})")
    return cocok


def jalankan_cek_manual():
    """
    Menjalankan perhitungan manual sesuai Bab IV 4.1.
    """
    print("=" * 60)
    print("CEK MANUAL SESUAI BAB IV 4.1")
    print("21 data pertama, p=2, k=2, pusat awal = pola 1 dan pola 2")
    print("=" * 60)

    # Data 21 kurs pertama (Tabel 4.1)
    kurs = [
        15788.55,  # 1. 12/10/2023
        15780.51,  # 2. 13/10/2023
        15787.55,  # 3. 16/10/2023
        15794.58,  # 4. 17/10/2023
        15796.59,  # 5. 18/10/2023
        15809.66,  # 6. 19/10/2023
        15917.19,  # 7. 20/10/2023
        15935.28,  # 8. 23/10/2023
        16022.72,  # 9. 24/10/2023
        15948.34,  # 10. 25/10/2023
        15950.35,  # 11. 26/10/2023
        16012.67,  # 12. 27/10/2023
        16020.70,  # 13. 30/10/2023
        15995.58,  # 14. 31/10/2023 (validasi)
        15976.49,  # 15. 01/11/2023 (validasi)
        16025.73,  # 16. 02/11/2023 (validasi)
        15940.31,  # 17. 03/11/2023 (validasi)
        15849.85,  # 18. 06/11/2023 (uji)
        15627.75,  # 19. 07/11/2023 (uji)
        15670.97,  # 20. 08/11/2023 (uji)
        15707.15,  # 21. 09/11/2023 (uji)
    ]

    hasil = {'semua_cocok': True, 'detail': {}}

    # 1. Differencing
    print("\n--- 1. DIFFERENCING ---")
    selisih = [kurs[t] - kurs[t - 1] for t in range(1, len(kurs))]
    print(f"Jumlah selisih: {len(selisih)}")

    # Verifikasi beberapa selisih dari Tabel 4.1
    selisih_diharapkan = [
        -8.04, 7.04, 7.03, 2.01, 13.07, 107.53, 18.09, 87.44, -74.38, 2.01,
        62.32, 8.03, -25.12, -19.09, 49.24, -85.42, -90.46, -222.10, 43.22, 36.18
    ]
    for i, (hitung, diharapkan) in enumerate(zip(selisih, selisih_diharapkan)):
        if abs(hitung - diharapkan) > 0.01:
            print(f"  ✗ d{i+2}: {hitung:.2f} (diharapkan {diharapkan:.2f})")
            hasil['semua_cocok'] = False

    print("  ✓ Semua selisih cocok dengan Tabel 4.1")

    # 2. Pembagian data: 12 latih, 4 validasi, 4 uji
    print("\n--- 2. PEMBAGIAN DATA ---")
    n_selisih = len(selisih)  # 20
    n_latih = 12
    n_validasi = 4
    n_uji = 4

    selisih_latih = selisih[:n_latih]  # d2 - d13
    selisih_validasi = selisih[n_latih:n_latih + n_validasi]  # d14 - d17
    selisih_uji = selisih[n_latih + n_validasi:]  # d18 - d21

    print(f"  Latih: {n_latih} (d2-d13)")
    print(f"  Validasi: {n_validasi} (d14-d17)")
    print(f"  Uji: {n_uji} (d18-d21)")

    # 3. Normalisasi
    print("\n--- 3. NORMALISASI ---")
    d_min = min(selisih_latih)
    d_max = max(selisih_latih)
    rentang = d_max - d_min

    hasil['detail']['d_min'] = d_min
    hasil['detail']['d_max'] = d_max

    hasil['semua_cocok'] &= bandingkan("d_min", d_min, -74.38, 0.01)
    hasil['semua_cocok'] &= bandingkan("d_max", d_max, 107.53, 0.01)

    # Normalisasi semua selisih
    selisih_norm_latih = [(d - d_min) / rentang for d in selisih_latih]
    selisih_norm_validasi = [(d - d_min) / rentang for d in selisih_validasi]
    selisih_norm_uji = [(d - d_min) / rentang for d in selisih_uji]

    # Verifikasi beberapa nilai normalisasi dari Tabel 4.2
    print("\n  Verifikasi normalisasi (Tabel 4.2):")
    norm_diharapkan = {
        0: 0.364686,  # d2
        1: 0.447584,  # d3
        5: 1.000000,  # d7
        8: 0.000000,  # d10
    }
    for idx, diharapkan in norm_diharapkan.items():
        hasil['semua_cocok'] &= bandingkan(f"d'{idx+2}", selisih_norm_latih[idx], diharapkan)

    # 4. Sliding window dengan p=2
    print("\n--- 4. SLIDING WINDOW (p=2) ---")
    p = 2
    pola_input = []
    target = []

    for t in range(p, len(selisih_norm_latih)):
        x = [selisih_norm_latih[t - 2], selisih_norm_latih[t - 1]]
        pola_input.append(x)
        target.append(selisih_norm_latih[t])

    print(f"  Jumlah pola latih: {len(pola_input)}")

    # Verifikasi pola dari Tabel 4.3
    print("\n  Verifikasi pola (Tabel 4.3):")
    pola_diharapkan = [
        ([0.364686, 0.447584], 0.447529),  # Pola 1, target d4
        ([0.447584, 0.447529], 0.419933),  # Pola 2, target d5
    ]
    for i, (input_diharapkan, target_diharapkan) in enumerate(pola_diharapkan):
        for j, (hitung, diharapkan) in enumerate(zip(pola_input[i], input_diharapkan)):
            hasil['semua_cocok'] &= bandingkan(f"Pola {i+1} x{j+1}", hitung, diharapkan)
        hasil['semua_cocok'] &= bandingkan(f"Pola {i+1} target", target[i], target_diharapkan)

    # 5. K-Means dengan pusat awal = pola 1 dan pola 2
    print("\n--- 5. K-MEANS (k=2) ---")
    # Pusat awal = pola 1 dan pola 2
    pusat_awal = [pola_input[0][:], pola_input[1][:]]
    print(f"  Pusat awal c1: ({pusat_awal[0][0]:.6f}, {pusat_awal[0][1]:.6f})")
    print(f"  Pusat awal c2: ({pusat_awal[1][0]:.6f}, {pusat_awal[1][1]:.6f})")

    hasil_kmeans = kmeans(pola_input, k=2, pusat_awal=pusat_awal)
    pusat = hasil_kmeans['pusat']

    hasil['detail']['pusat'] = pusat

    print(f"\n  Pusat akhir setelah {hasil_kmeans['iterasi']} iterasi:")
    hasil['semua_cocok'] &= bandingkan("c1[0]", pusat[0][0], 0.182343)
    hasil['semua_cocok'] &= bandingkan("c1[1]", pusat[0][1], 0.433758)
    hasil['semua_cocok'] &= bandingkan("c2[0]", pusat[1][0], 0.576700)
    hasil['semua_cocok'] &= bandingkan("c2[1]", pusat[1][1], 0.562194)

    # 6. Hitung D_max dan sigma
    print("\n--- 6. D_MAX DAN SIGMA ---")
    dmax = hitung_dmax(pusat)
    sigma = hitung_sigma(dmax, k=2)
    dua_sigma_kuadrat = 2 * sigma * sigma

    hasil['detail']['dmax'] = dmax
    hasil['detail']['sigma'] = sigma
    hasil['detail']['dua_sigma_kuadrat'] = dua_sigma_kuadrat

    hasil['semua_cocok'] &= bandingkan("D_max", dmax, 0.414745)
    hasil['semua_cocok'] &= bandingkan("sigma", sigma, 0.207372)
    hasil['semua_cocok'] &= bandingkan("2*sigma^2", dua_sigma_kuadrat, 0.086007)

    # 7. Aktivasi Gaussian dan bobot
    print("\n--- 7. AKTIVASI GAUSSIAN DAN BOBOT ---")
    Phi = hitung_aktivasi_semua(pola_input, pusat, sigma)
    bobot = hitung_bobot_least_squares(Phi, target)

    hasil['detail']['bobot'] = bobot

    hasil['semua_cocok'] &= bandingkan("w0", bobot[0], 0.484640)
    hasil['semua_cocok'] &= bandingkan("w1", bobot[1], 0.370851)
    hasil['semua_cocok'] &= bandingkan("w2", bobot[2], -0.158269)

    # 8. Validasi
    print("\n--- 8. VALIDASI ---")
    # Input validasi: 2 selisih terakhir dari latih + validasi
    pola_validasi_input = []
    pola_validasi_target = selisih_norm_validasi[:]
    kurs_sebelum_validasi = []

    # Input pertama validasi adalah (d'12, d'13)
    jendela = [selisih_norm_latih[-2], selisih_norm_latih[-1]]  # d'12, d'13
    for i in range(len(selisih_norm_validasi)):
        pola_validasi_input.append(jendela[:])
        # Kurs sebelumnya untuk t=14 adalah kurs[13] = y13
        kurs_sebelum_validasi.append(kurs[n_latih + i])  # kurs[12], kurs[13], kurs[14], kurs[15]
        # Geser jendela
        jendela = [jendela[1], selisih_norm_validasi[i]]

    # Hitung prediksi validasi
    prediksi_norm_val = []
    prediksi_selisih_val = []
    prediksi_kurs_val = []

    for i, x in enumerate(pola_validasi_input):
        d_pred_norm = prediksi_rbf(x, pusat, sigma, bobot)
        d_pred = d_pred_norm * rentang + d_min
        d_pred = round(d_pred, 2)
        y_pred = kurs_sebelum_validasi[i] + d_pred
        y_pred = round(y_pred, 2)

        prediksi_norm_val.append(d_pred_norm)
        prediksi_selisih_val.append(d_pred)
        prediksi_kurs_val.append(y_pred)

    # Kurs aktual validasi
    kurs_aktual_val = kurs[n_latih + 1:n_latih + 1 + n_validasi]  # y14, y15, y16, y17

    # Metrik validasi
    mape_val = hitung_mape(kurs_aktual_val, prediksi_kurs_val)
    rmse_val = hitung_rmse(kurs_aktual_val, prediksi_kurs_val)
    mae_val = hitung_mae(kurs_aktual_val, prediksi_kurs_val)

    hasil['detail']['validasi'] = {
        'mape': mape_val,
        'rmse': rmse_val,
        'mae': mae_val,
        'prediksi': prediksi_kurs_val,
        'aktual': kurs_aktual_val
    }

    print("  Prediksi validasi:")
    for i in range(n_validasi):
        print(f"    t={n_latih+2+i}: prediksi Rp{prediksi_kurs_val[i]:,.2f}, aktual Rp{kurs_aktual_val[i]:,.2f}")

    hasil['semua_cocok'] &= bandingkan("MAPE validasi (%)", mape_val, 0.3064, 0.001)
    hasil['semua_cocok'] &= bandingkan("RMSE validasi (Rp)", rmse_val, 63.95, 0.1)
    hasil['semua_cocok'] &= bandingkan("MAE validasi (Rp)", mae_val, 48.91, 0.1)

    # 9. Pengujian
    print("\n--- 9. PENGUJIAN ---")
    # Input uji: 2 selisih terakhir dari validasi + uji
    pola_uji_input = []
    kurs_sebelum_uji = []

    # Jendela awal: d'16, d'17
    jendela = [selisih_norm_validasi[-2], selisih_norm_validasi[-1]]
    for i in range(len(selisih_norm_uji)):
        pola_uji_input.append(jendela[:])
        kurs_sebelum_uji.append(kurs[n_latih + n_validasi + i])  # kurs[16], kurs[17], kurs[18], kurs[19]
        jendela = [jendela[1], selisih_norm_uji[i]]

    # Hitung prediksi uji
    prediksi_norm_uji = []
    prediksi_selisih_uji = []
    prediksi_kurs_uji = []

    for i, x in enumerate(pola_uji_input):
        d_pred_norm = prediksi_rbf(x, pusat, sigma, bobot)
        d_pred = d_pred_norm * rentang + d_min
        d_pred = round(d_pred, 2)
        y_pred = kurs_sebelum_uji[i] + d_pred
        y_pred = round(y_pred, 2)

        prediksi_norm_uji.append(d_pred_norm)
        prediksi_selisih_uji.append(d_pred)
        prediksi_kurs_uji.append(y_pred)

    # Kurs aktual uji
    kurs_aktual_uji = kurs[n_latih + n_validasi + 1:]  # y18, y19, y20, y21

    # Metrik uji
    mape_uji = hitung_mape(kurs_aktual_uji, prediksi_kurs_uji)
    rmse_uji = hitung_rmse(kurs_aktual_uji, prediksi_kurs_uji)
    mae_uji = hitung_mae(kurs_aktual_uji, prediksi_kurs_uji)
    akurasi_uji = 100 - mape_uji

    hasil['detail']['uji'] = {
        'mape': mape_uji,
        'rmse': rmse_uji,
        'mae': mae_uji,
        'akurasi': akurasi_uji,
        'prediksi': prediksi_kurs_uji,
        'aktual': kurs_aktual_uji
    }

    print("  Prediksi uji:")
    for i in range(n_uji):
        print(f"    t={n_latih+n_validasi+2+i}: prediksi Rp{prediksi_kurs_uji[i]:,.2f}, aktual Rp{kurs_aktual_uji[i]:,.2f}")

    hasil['semua_cocok'] &= bandingkan("MAPE uji (%)", mape_uji, 0.6266, 0.001)
    hasil['semua_cocok'] &= bandingkan("RMSE uji (Rp)", rmse_uji, 130.89, 0.1)
    hasil['semua_cocok'] &= bandingkan("MAE uji (Rp)", mae_uji, 98.33, 0.1)
    hasil['semua_cocok'] &= bandingkan("Akurasi uji (%)", akurasi_uji, 99.37, 0.01)

    # 10. Peramalan 5 hari
    print("\n--- 10. PERAMALAN 5 HARI ---")
    # Input: d'20, d'21
    jendela = [selisih_norm_uji[-2], selisih_norm_uji[-1]]  # d'20, d'21
    kurs_sekarang = kurs[-1]  # y21 = 15707.15

    ramalan_diharapkan = [15698.25, 15702.06, 15748.98, 15760.64, 15754.87]
    ramalan_hitung = []

    for h in range(5):
        d_pred_norm = prediksi_rbf(jendela, pusat, sigma, bobot)
        d_pred = d_pred_norm * rentang + d_min
        d_pred = round(d_pred, 2)
        y_pred = kurs_sekarang + d_pred
        y_pred = round(y_pred, 2)

        ramalan_hitung.append(y_pred)

        # Update
        jendela = [jendela[1], d_pred_norm]
        kurs_sekarang = y_pred

    hasil['detail']['ramalan'] = ramalan_hitung

    for h in range(5):
        hasil['semua_cocok'] &= bandingkan(f"Ramalan h={h+1}", ramalan_hitung[h], ramalan_diharapkan[h], 0.01)

    # Ringkasan
    print("\n" + "=" * 60)
    if hasil['semua_cocok']:
        print("✓ SEMUA NILAI COCOK DENGAN BAB IV 4.1")
    else:
        print("✗ ADA NILAI YANG TIDAK COCOK")
    print("=" * 60)

    return hasil


def simpan_hasil_cek_manual(hasil, path_output=None):
    """Menyimpan hasil cek manual ke JSON."""
    if path_output is None:
        dir_saat_ini = os.path.dirname(os.path.abspath(__file__))
        path_output = os.path.join(dir_saat_ini, '..', 'data', 'hasil', 'cek_manual.json')

    os.makedirs(os.path.dirname(path_output), exist_ok=True)

    with open(path_output, 'w', encoding='utf-8') as f:
        json.dump(hasil, f, indent=2, ensure_ascii=False)

    print(f"\nHasil disimpan ke: {path_output}")


if __name__ == '__main__':
    hasil = jalankan_cek_manual()
    simpan_hasil_cek_manual(hasil)
