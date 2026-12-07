"""
Modul untuk menghitung Partial Autocorrelation Function (PACF)
menggunakan algoritma Durbin-Levinson.
"""


def hitung_autokovarians(data, lag):
    """
    Menghitung autokovarians pada lag tertentu.
    γ(k) = (1/n) * Σ (x_t - mean) * (x_{t+k} - mean)
    """
    n = len(data)
    if lag >= n:
        return 0.0

    mean = sum(data) / n
    total = 0.0
    for t in range(n - lag):
        total += (data[t] - mean) * (data[t + lag] - mean)
    return total / n


def hitung_acf(data, lag_maks):
    """
    Menghitung Autocorrelation Function (ACF) untuk lag 0 sampai lag_maks.
    ρ(k) = γ(k) / γ(0)
    """
    gamma_0 = hitung_autokovarians(data, 0)
    if gamma_0 == 0:
        return [1.0] + [0.0] * lag_maks

    acf = []
    for k in range(lag_maks + 1):
        gamma_k = hitung_autokovarians(data, k)
        acf.append(gamma_k / gamma_0)
    return acf


def hitung_pacf_durbin_levinson(data, lag_maks):
    """
    Menghitung PACF menggunakan algoritma Durbin-Levinson.

    Algoritma:
    1. φ_11 = ρ(1)
    2. Untuk k = 2, 3, ..., lag_maks:
       φ_kk = (ρ(k) - Σ_{j=1}^{k-1} φ_{k-1,j} * ρ(k-j)) / (1 - Σ_{j=1}^{k-1} φ_{k-1,j} * ρ(j))
       φ_kj = φ_{k-1,j} - φ_kk * φ_{k-1,k-j}  untuk j = 1, ..., k-1

    Returns:
        list: Nilai PACF untuk lag 1 sampai lag_maks (indeks 0 = lag 1)
    """
    # Hitung ACF
    acf = hitung_acf(data, lag_maks)

    # PACF hasil
    pacf = []

    # Simpan koefisien φ dari iterasi sebelumnya
    phi_prev = []

    for k in range(1, lag_maks + 1):
        if k == 1:
            # φ_11 = ρ(1)
            phi_kk = acf[1]
            phi_prev = [phi_kk]
        else:
            # Hitung pembilang: ρ(k) - Σ φ_{k-1,j} * ρ(k-j)
            pembilang = acf[k]
            for j in range(1, k):
                pembilang -= phi_prev[j - 1] * acf[k - j]

            # Hitung penyebut: 1 - Σ φ_{k-1,j} * ρ(j)
            penyebut = 1.0
            for j in range(1, k):
                penyebut -= phi_prev[j - 1] * acf[j]

            # Hindari pembagian dengan nol
            if abs(penyebut) < 1e-12:
                phi_kk = 0.0
            else:
                phi_kk = pembilang / penyebut

            # Update koefisien: φ_kj = φ_{k-1,j} - φ_kk * φ_{k-1,k-j}
            phi_baru = []
            for j in range(1, k):
                phi_baru.append(phi_prev[j - 1] - phi_kk * phi_prev[k - j - 1])
            phi_baru.append(phi_kk)
            phi_prev = phi_baru

        pacf.append(phi_kk)

    return pacf


def cari_lag_signifikan(pacf_values, n):
    """
    Mencari lag yang signifikan berdasarkan batas ±1.96/√n.

    Args:
        pacf_values: list nilai PACF (indeks 0 = lag 1)
        n: jumlah data yang digunakan untuk menghitung PACF

    Returns:
        dict dengan keys:
            - batas: nilai batas signifikansi
            - lag_signifikan: list lag yang signifikan
            - lag_maks: lag signifikan tertinggi
    """
    import math

    batas = 1.96 / math.sqrt(n)

    lag_signifikan = []
    for i, nilai in enumerate(pacf_values):
        lag = i + 1  # indeks 0 = lag 1
        if abs(nilai) > batas:
            lag_signifikan.append(lag)

    return {
        'batas': batas,
        'lag_signifikan': lag_signifikan,
        'lag_maks': max(lag_signifikan) if lag_signifikan else 0
    }


def analisis_pacf(data, lag_maks=20):
    """
    Melakukan analisis PACF lengkap pada data.

    Returns:
        dict dengan:
            - pacf_values: list nilai PACF lag 1-lag_maks
            - batas: batas signifikansi
            - lag_signifikan: list lag yang signifikan
            - kandidat_p: range 1 sampai lag signifikan terbesar
    """
    n = len(data)
    pacf_values = hitung_pacf_durbin_levinson(data, lag_maks)
    hasil_signifikan = cari_lag_signifikan(pacf_values, n)

    lag_maks_signifikan = hasil_signifikan['lag_maks']
    kandidat_p = list(range(1, lag_maks_signifikan + 1)) if lag_maks_signifikan > 0 else [1]

    return {
        'pacf_values': pacf_values,
        'batas': hasil_signifikan['batas'],
        'lag_signifikan': hasil_signifikan['lag_signifikan'],
        'kandidat_p': kandidat_p,
        'n': n
    }
