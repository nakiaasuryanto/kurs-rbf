"""
Modul evaluasi model: MAPE, RMSE, MAE, dan kategori MAPE.
"""

import math


def hitung_mape(aktual, prediksi):
    """
    Menghitung Mean Absolute Percentage Error.
    MAPE = (1/n) * Σ |y - ŷ| / |y| * 100
    """
    n = len(aktual)
    if n == 0:
        return 0.0

    total = 0.0
    for i in range(n):
        if aktual[i] != 0:
            total += abs(aktual[i] - prediksi[i]) / abs(aktual[i])

    return (total / n) * 100


def hitung_rmse(aktual, prediksi):
    """
    Menghitung Root Mean Squared Error.
    RMSE = √((1/n) * Σ (y - ŷ)²)
    """
    n = len(aktual)
    if n == 0:
        return 0.0

    total = 0.0
    for i in range(n):
        total += (aktual[i] - prediksi[i]) ** 2

    return math.sqrt(total / n)


def hitung_mae(aktual, prediksi):
    """
    Menghitung Mean Absolute Error.
    MAE = (1/n) * Σ |y - ŷ|
    """
    n = len(aktual)
    if n == 0:
        return 0.0

    total = 0.0
    for i in range(n):
        total += abs(aktual[i] - prediksi[i])

    return total / n


def kategori_mape(mape):
    """
    Menentukan kategori MAPE berdasarkan Lewis (1982).

    Returns:
        str: "Sangat Baik" / "Baik" / "Cukup" / "Buruk"
    """
    if mape < 10:
        return "Sangat Baik"
    elif mape < 20:
        return "Baik"
    elif mape < 50:
        return "Cukup"
    else:
        return "Buruk"


def hitung_akurasi(mape):
    """
    Menghitung akurasi dari MAPE.
    Akurasi = 100% - MAPE
    """
    return 100 - mape


def evaluasi_lengkap(aktual, prediksi):
    """
    Melakukan evaluasi lengkap: MAPE, RMSE, MAE, akurasi, dan kategori.

    Returns:
        dict dengan semua metrik
    """
    mape = hitung_mape(aktual, prediksi)
    rmse = hitung_rmse(aktual, prediksi)
    mae = hitung_mae(aktual, prediksi)
    akurasi = hitung_akurasi(mape)
    kategori = kategori_mape(mape)

    return {
        'mape': mape,
        'rmse': rmse,
        'mae': mae,
        'akurasi': akurasi,
        'kategori': kategori,
        'n': len(aktual)
    }
