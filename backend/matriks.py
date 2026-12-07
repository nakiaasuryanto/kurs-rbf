"""
Modul operasi matriks untuk jaringan RBF.
Semua fungsi ditulis sendiri tanpa numpy.
"""

import math

def buat_matriks(baris, kolom, nilai=0.0):
    """Membuat matriks baris x kolom dengan nilai awal."""
    return [[nilai for _ in range(kolom)] for _ in range(baris)]


def transpose(A):
    """Mengembalikan transpose dari matriks A."""
    baris = len(A)
    kolom = len(A[0])
    hasil = buat_matriks(kolom, baris)
    for i in range(baris):
        for j in range(kolom):
            hasil[j][i] = A[i][j]
    return hasil


def kali_matriks(A, B):
    """Mengalikan matriks A dengan B."""
    baris_A = len(A)
    kolom_A = len(A[0])
    baris_B = len(B)
    kolom_B = len(B[0])

    if kolom_A != baris_B:
        raise ValueError(f"Dimensi tidak cocok: {baris_A}x{kolom_A} * {baris_B}x{kolom_B}")

    hasil = buat_matriks(baris_A, kolom_B)
    for i in range(baris_A):
        for j in range(kolom_B):
            total = 0.0
            for k in range(kolom_A):
                total += A[i][k] * B[k][j]
            hasil[i][j] = total
    return hasil


def kali_matriks_vektor(A, v):
    """Mengalikan matriks A dengan vektor v (kolom)."""
    baris = len(A)
    kolom = len(A[0])
    if kolom != len(v):
        raise ValueError(f"Dimensi tidak cocok: matriks {baris}x{kolom}, vektor {len(v)}")

    hasil = []
    for i in range(baris):
        total = 0.0
        for j in range(kolom):
            total += A[i][j] * v[j]
        hasil.append(total)
    return hasil


def invers_gauss_jordan(A):
    """
    Menghitung invers matriks A dengan metode Gauss-Jordan + pivot parsial.
    Mengembalikan None jika matriks singular.
    """
    n = len(A)

    # Cek matriks persegi
    for baris in A:
        if len(baris) != n:
            raise ValueError("Matriks harus persegi")

    # Buat augmented matrix [A | I]
    aug = []
    for i in range(n):
        baris_baru = A[i][:] + [1.0 if j == i else 0.0 for j in range(n)]
        aug.append(baris_baru)

    # Eliminasi Gauss dengan pivot parsial
    for col in range(n):
        # Cari pivot terbesar di kolom ini
        maks_val = abs(aug[col][col])
        maks_baris = col
        for baris in range(col + 1, n):
            if abs(aug[baris][col]) > maks_val:
                maks_val = abs(aug[baris][col])
                maks_baris = baris

        # Tukar baris jika perlu
        if maks_baris != col:
            aug[col], aug[maks_baris] = aug[maks_baris], aug[col]

        # Cek singular
        pivot = aug[col][col]
        if abs(pivot) < 1e-12:
            return None  # Matriks singular

        # Normalisasi baris pivot
        for j in range(2 * n):
            aug[col][j] /= pivot

        # Eliminasi kolom di baris lain
        for baris in range(n):
            if baris != col:
                faktor = aug[baris][col]
                for j in range(2 * n):
                    aug[baris][j] -= faktor * aug[col][j]

    # Ambil bagian kanan (matriks invers)
    invers = []
    for i in range(n):
        invers.append(aug[i][n:])

    return invers


def jarak_euclid(x, y):
    """Menghitung jarak Euclidean antara dua vektor."""
    if len(x) != len(y):
        raise ValueError("Dimensi vektor harus sama")

    total = 0.0
    for i in range(len(x)):
        total += (x[i] - y[i]) ** 2
    return math.sqrt(total)


def jarak_euclid_kuadrat(x, y):
    """Menghitung kuadrat jarak Euclidean (tanpa sqrt, untuk efisiensi)."""
    if len(x) != len(y):
        raise ValueError("Dimensi vektor harus sama")

    total = 0.0
    for i in range(len(x)):
        total += (x[i] - y[i]) ** 2
    return total
