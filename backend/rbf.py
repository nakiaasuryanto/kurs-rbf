"""
Modul jaringan Radial Basis Function (RBF).
Berisi K-Means clustering, fungsi Gaussian, dan perhitungan bobot least squares.
"""

import math
import random
from matriks import (
    buat_matriks, transpose, kali_matriks, kali_matriks_vektor,
    invers_gauss_jordan, jarak_euclid, jarak_euclid_kuadrat
)


def kmeans(pola_input, k, seed=42, pusat_awal=None, maks_iterasi=1000):
    """
    Algoritma K-Means untuk menentukan pusat neuron tersembunyi.

    Args:
        pola_input: list of list, setiap elemen adalah vektor input
        k: jumlah cluster
        seed: random seed untuk reproduksibilitas
        pusat_awal: list pusat awal (opsional, untuk mode manual)
        maks_iterasi: batas iterasi maksimum

    Returns:
        dict dengan:
            - pusat: list pusat cluster akhir
            - cluster_kosong: True jika ada cluster tanpa anggota
            - iterasi: jumlah iterasi yang dijalankan
    """
    n = len(pola_input)
    dim = len(pola_input[0])

    if k > n:
        return {'pusat': None, 'cluster_kosong': True, 'iterasi': 0}

    # Inisialisasi pusat: gunakan k pola pertama (bukan random)
    if pusat_awal is not None:
        pusat = [p[:] for p in pusat_awal]
    else:
        # Pola ke-1 sampai ke-k sebagai pusat awal
        pusat = [pola_input[i][:] for i in range(k)]

    cluster_lama = [-1] * n

    for iterasi in range(maks_iterasi):
        # Assign setiap pola ke cluster terdekat
        cluster_baru = []
        for i in range(n):
            jarak_min = float('inf')
            cluster_terdekat = 0
            for j in range(k):
                jarak = jarak_euclid(pola_input[i], pusat[j])
                if jarak < jarak_min:
                    jarak_min = jarak
                    cluster_terdekat = j
            cluster_baru.append(cluster_terdekat)

        # Cek konvergensi
        if cluster_baru == cluster_lama:
            break
        cluster_lama = cluster_baru[:]

        # Hitung pusat baru
        pusat_baru = []
        ada_cluster_kosong = False
        for j in range(k):
            # Kumpulkan anggota cluster j
            anggota = [pola_input[i] for i in range(n) if cluster_baru[i] == j]
            if len(anggota) == 0:
                ada_cluster_kosong = True
                break
            # Hitung centroid
            centroid = []
            for d in range(dim):
                rata = sum(anggota[m][d] for m in range(len(anggota))) / len(anggota)
                centroid.append(rata)
            pusat_baru.append(centroid)

        if ada_cluster_kosong:
            return {'pusat': None, 'cluster_kosong': True, 'iterasi': iterasi + 1}

        pusat = pusat_baru

    return {'pusat': pusat, 'cluster_kosong': False, 'iterasi': iterasi + 1}


def hitung_dmax(pusat):
    """
    Menghitung D_max = jarak maksimum antara dua pusat.
    """
    k = len(pusat)
    if k < 2:
        return 0.0

    dmax = 0.0
    for i in range(k):
        for j in range(i + 1, k):
            jarak = jarak_euclid(pusat[i], pusat[j])
            if jarak > dmax:
                dmax = jarak
    return dmax


def hitung_sigma(dmax, k):
    """
    Menghitung lebar (spread) σ = D_max / √(2k)
    """
    if k <= 0:
        return 0.0
    return dmax / math.sqrt(2 * k)


def fungsi_gaussian(x, pusat, sigma):
    """
    Menghitung nilai aktivasi Gaussian.
    φ(x) = exp(-‖x - c‖² / 2σ²)
    """
    if sigma == 0:
        return 0.0
    jarak_kuadrat = jarak_euclid_kuadrat(x, pusat)
    return math.exp(-jarak_kuadrat / (2 * sigma * sigma))


def hitung_aktivasi_semua(pola_input, pusat, sigma):
    """
    Menghitung matriks aktivasi Φ untuk semua pola dan semua pusat.
    Kolom pertama bernilai 1 untuk bias.

    Returns:
        Matriks Φ berukuran N x (k+1)
    """
    n = len(pola_input)
    k = len(pusat)

    Phi = []
    for i in range(n):
        baris = [1.0]  # Bias
        for j in range(k):
            phi_ij = fungsi_gaussian(pola_input[i], pusat[j], sigma)
            baris.append(phi_ij)
        Phi.append(baris)
    return Phi


def hitung_bobot_least_squares(Phi, target):
    """
    Menghitung bobot dengan metode least squares.
    w = (Φ^T Φ)^(-1) Φ^T y

    Returns:
        list bobot [w0, w1, w2, ...] atau None jika matriks singular
    """
    # Φ^T
    Phi_T = transpose(Phi)

    # Φ^T Φ
    Phi_T_Phi = kali_matriks(Phi_T, Phi)

    # (Φ^T Φ)^(-1)
    Phi_T_Phi_inv = invers_gauss_jordan(Phi_T_Phi)
    if Phi_T_Phi_inv is None:
        return None  # Matriks singular

    # Φ^T y (y sebagai vektor kolom)
    Phi_T_y = kali_matriks_vektor(Phi_T, target)

    # w = (Φ^T Φ)^(-1) Φ^T y
    bobot = kali_matriks_vektor(Phi_T_Phi_inv, Phi_T_y)

    return bobot


def prediksi_rbf(x, pusat, sigma, bobot):
    """
    Menghitung output jaringan RBF untuk satu input.
    ŷ = w0 + Σ wj * φj(x)
    """
    k = len(pusat)
    hasil = bobot[0]  # w0 (bias)
    for j in range(k):
        phi_j = fungsi_gaussian(x, pusat[j], sigma)
        hasil += bobot[j + 1] * phi_j
    return hasil


def latih_rbf(pola_input, target, k, seed=42, pusat_awal=None):
    """
    Melatih jaringan RBF untuk kombinasi (p, k) tertentu.

    Args:
        pola_input: list of list, setiap elemen adalah vektor input
        target: list nilai target
        k: jumlah neuron tersembunyi
        seed: random seed
        pusat_awal: pusat awal untuk K-Means (opsional)

    Returns:
        dict dengan:
            - berhasil: True jika pelatihan berhasil
            - pusat: list pusat cluster
            - sigma: lebar fungsi Gaussian
            - bobot: list bobot [w0, w1, ...]
            - dmax: jarak maksimum antar pusat
            - pesan: pesan error jika gagal
    """
    # K-Means
    hasil_kmeans = kmeans(pola_input, k, seed=seed, pusat_awal=pusat_awal)
    if hasil_kmeans['cluster_kosong']:
        return {
            'berhasil': False,
            'pusat': None,
            'sigma': None,
            'bobot': None,
            'dmax': None,
            'pesan': f'K-Means menghasilkan cluster kosong untuk k={k}'
        }

    pusat = hasil_kmeans['pusat']

    # Hitung sigma
    dmax = hitung_dmax(pusat)
    sigma = hitung_sigma(dmax, k)

    # Hitung aktivasi
    Phi = hitung_aktivasi_semua(pola_input, pusat, sigma)

    # Hitung bobot
    bobot = hitung_bobot_least_squares(Phi, target)
    if bobot is None:
        return {
            'berhasil': False,
            'pusat': pusat,
            'sigma': sigma,
            'bobot': None,
            'dmax': dmax,
            'pesan': f'Matriks singular untuk k={k}'
        }

    return {
        'berhasil': True,
        'pusat': pusat,
        'sigma': sigma,
        'bobot': bobot,
        'dmax': dmax,
        'iterasi_kmeans': hasil_kmeans['iterasi'],
        'pesan': None
    }
