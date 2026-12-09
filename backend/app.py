"""
Flask server untuk API RBF.
"""

import os
import json
from flask import Flask, request, jsonify

from datetime import datetime, timedelta
from proses import jalankan_proses_lengkap, simpan_hasil, PATH_EXCEL, PATH_CSV_CACHE, DIR_HASIL
from ambil_data import muat_data_penelitian, validasi_data, ambil_dari_api_bi_resmi
from cek_manual import jalankan_cek_manual

app = Flask(__name__)

# Cache hasil terakhir
_hasil_terakhir = None


@app.after_request
def add_cors_headers(response):
    """Tambah header CORS."""
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response


@app.route('/api/status', methods=['GET'])
def status():
    """Cek status server."""
    return jsonify({'status': 'ok', 'message': 'Server RBF berjalan'})


@app.route('/api/data', methods=['GET'])
def get_data():
    """GET /api/data?sumber=penelitian|terbaru"""
    sumber = request.args.get('sumber', 'penelitian')

    try:
        data = muat_data_penelitian(PATH_EXCEL, PATH_CSV_CACHE)
        validasi = validasi_data(data)

        result = {
            'sumber': sumber,
            'periode': '12 Oktober 2023 - 12 Oktober 2026',
            'jumlah': len(data),
            'validasi': validasi,
            'data': [
                {
                    'tanggal': d['tanggal'].strftime('%Y-%m-%d'),
                    'kurs_jual': round(d['kurs_jual'], 2)
                }
                for d in data
            ]
        }
        return jsonify(result)

    except Exception as e:
        return jsonify({'error': f'Error memuat data: {str(e)}'}), 500


@app.route('/api/latih', methods=['POST', 'OPTIONS'])
def latih():
    """POST /api/latih - Jalankan pelatihan."""
    if request.method == 'OPTIONS':
        return '', 200

    global _hasil_terakhir

    try:
        params = request.get_json() or {}

        k_batas = params.get('k_batas', 15)
        sumber = params.get('sumber', 'makalah')
        tanggal_mulai = params.get('tanggal_mulai')
        tanggal_akhir = params.get('tanggal_akhir')
        mata_uang = params.get('mata_uang', 'USD')

        print(f"Memulai pelatihan dengan k_batas={k_batas}, sumber={sumber}, mata_uang={mata_uang}")

        # Set parameter berdasarkan sumber
        fixed_p = None
        fixed_k = None
        hanya_hari_kerja = False
        use_api_bi_resmi = False
        use_api = False

        if sumber == 'makalah':
            # Data sesuai makalah: 12 Okt 2023 - 12 Okt 2026, USD
            # 714 data dari API BI resmi (hanya hari kerja)
            # p dan k dihitung otomatis via PACF dan validasi
            tanggal_mulai = '2023-10-12'
            tanggal_akhir = '2026-10-12'
            mata_uang = 'USD'
            use_api_bi_resmi = True  # Pakai API BI resmi
        elif sumber == 'api':
            # Data dari API: gunakan tanggal dan mata uang yang diberikan
            use_api = True
        else:
            # Default: semua data dari API
            use_api = True

        # Jalankan proses
        hasil = jalankan_proses_lengkap(
            k_batas=k_batas,
            tanggal_mulai=tanggal_mulai,
            tanggal_akhir=tanggal_akhir,
            use_api=use_api,
            mata_uang=mata_uang,
            fixed_p=fixed_p,
            fixed_k=fixed_k,
            hanya_hari_kerja=hanya_hari_kerja,
            use_api_bi_resmi=use_api_bi_resmi
        )

        # Simpan hasil
        simpan_hasil(hasil)
        _hasil_terakhir = hasil

        return jsonify({'status': 'berhasil', 'hasil': hasil})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Error saat pelatihan: {str(e)}'}), 500


@app.route('/api/hasil', methods=['GET'])
def get_hasil():
    """GET /api/hasil - Ambil hasil terakhir."""
    global _hasil_terakhir

    try:
        if _hasil_terakhir is not None:
            return jsonify(_hasil_terakhir)

        path_hasil = os.path.join(DIR_HASIL, 'hasil_lengkap.json')
        if os.path.exists(path_hasil):
            with open(path_hasil, 'r', encoding='utf-8') as f:
                hasil = json.load(f)
            _hasil_terakhir = hasil
            return jsonify(hasil)

        return jsonify({'error': 'Belum ada hasil. Jalankan /api/latih terlebih dahulu.'}), 404

    except Exception as e:
        return jsonify({'error': f'Error membaca hasil: {str(e)}'}), 500


@app.route('/api/cek-manual', methods=['GET'])
def cek_manual():
    """GET /api/cek-manual - Hasil cek manual Bab IV."""
    try:
        path_cek = os.path.join(DIR_HASIL, 'cek_manual.json')
        if os.path.exists(path_cek):
            with open(path_cek, 'r', encoding='utf-8') as f:
                hasil = json.load(f)
            return jsonify(hasil)

        hasil = jalankan_cek_manual()
        return jsonify(hasil)

    except Exception as e:
        return jsonify({'error': f'Error cek manual: {str(e)}'}), 500


@app.route('/api/kurs-terkini', methods=['GET'])
def kurs_terkini():
    """GET /api/kurs-terkini - Ambil kurs terbaru dari API BI resmi."""
    try:
        mata_uang = request.args.get('mts', 'USD')

        # Ambil data 7 hari terakhir (untuk cover weekend/libur)
        hari_ini = datetime.now()
        tujuh_hari_lalu = hari_ini - timedelta(days=7)

        data = ambil_dari_api_bi_resmi(
            tujuh_hari_lalu.strftime('%Y-%m-%d'),
            hari_ini.strftime('%Y-%m-%d'),
            mata_uang
        )

        if data and len(data) > 0:
            # Ambil data terbaru (terakhir dalam list)
            terbaru = data[-1]
            return jsonify({
                'tanggal': terbaru['tanggal'].strftime('%Y-%m-%d'),
                'kurs_jual': terbaru['kurs_jual'],
                'mata_uang': mata_uang
            })
        else:
            return jsonify({'error': 'Tidak ada data kurs terbaru'}), 404

    except Exception as e:
        return jsonify({'error': f'Error mengambil kurs: {str(e)}'}), 500


# Untuk development lokal dan production (Naxxway)
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    debug = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(host='0.0.0.0', port=port, debug=debug)
