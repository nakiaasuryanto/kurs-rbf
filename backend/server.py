"""
Server HTTP untuk API RBF.
Menggunakan http.server dari standard library.

Endpoints:
- GET /api/data?sumber=penelitian|terbaru
- POST /api/latih dengan body { sumber, k_batas }
- GET /api/hasil
- GET /api/cek-manual
"""

import os
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from proses import jalankan_proses_lengkap, simpan_hasil, PATH_EXCEL, PATH_CSV_CACHE, DIR_HASIL
from ambil_data import muat_data_penelitian, validasi_data
from cek_manual import jalankan_cek_manual


# Cache hasil terakhir
_hasil_terakhir = None


class APIHandler(BaseHTTPRequestHandler):
    """Handler untuk request HTTP."""

    def _set_cors_headers(self):
        """Set header CORS untuk mengizinkan akses dari frontend."""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def _send_json(self, data, status=200):
        """Kirim response JSON."""
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self._set_cors_headers()
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def _send_error(self, message, status=400):
        """Kirim response error."""
        self._send_json({'error': message}, status)

    def do_OPTIONS(self):
        """Handle preflight CORS request."""
        self.send_response(200)
        self._set_cors_headers()
        self.end_headers()

    def do_GET(self):
        """Handle GET request."""
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path == '/api/data':
            self._handle_get_data(query)
        elif path == '/api/hasil':
            self._handle_get_hasil()
        elif path == '/api/cek-manual':
            self._handle_cek_manual()
        elif path == '/api/status':
            self._send_json({'status': 'ok', 'message': 'Server RBF berjalan'})
        else:
            self._send_error('Endpoint tidak ditemukan', 404)

    def do_POST(self):
        """Handle POST request."""
        parsed = urlparse(self.path)
        path = parsed.path

        if path == '/api/latih':
            self._handle_latih()
        else:
            self._send_error('Endpoint tidak ditemukan', 404)

    def _handle_get_data(self, query):
        """
        GET /api/data?sumber=penelitian|terbaru
        Mengembalikan data kurs.
        """
        sumber = query.get('sumber', ['penelitian'])[0]

        try:
            if sumber == 'penelitian':
                data = muat_data_penelitian(PATH_EXCEL, PATH_CSV_CACHE)
                validasi = validasi_data(data)

                result = {
                    'sumber': 'penelitian',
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
                self._send_json(result)

            elif sumber == 'terbaru':
                # Untuk saat ini, hanya pakai data penelitian
                # API BI sering tidak bisa diakses
                data = muat_data_penelitian(PATH_EXCEL, PATH_CSV_CACHE)
                validasi = validasi_data(data)

                result = {
                    'sumber': 'penelitian',
                    'catatan': 'API BI tidak tersedia, menggunakan data penelitian',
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
                self._send_json(result)

            else:
                self._send_error(f'Sumber tidak valid: {sumber}')

        except Exception as e:
            self._send_error(f'Error memuat data: {str(e)}', 500)

    def _handle_latih(self):
        """
        POST /api/latih
        Body: { sumber: string, k_batas: number }
        Menjalankan pelatihan dan mengembalikan hasil.
        """
        global _hasil_terakhir

        try:
            # Baca body
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length > 0:
                body = self.rfile.read(content_length).decode('utf-8')
                params = json.loads(body)
            else:
                params = {}

            k_batas = params.get('k_batas', 15)
            sumber = params.get('sumber', 'penelitian')
            tanggal_mulai = params.get('tanggal_mulai')
            tanggal_akhir = params.get('tanggal_akhir')

            print(f"Memulai pelatihan dengan k_batas={k_batas}, sumber={sumber}")
            if sumber == 'api' and tanggal_mulai and tanggal_akhir:
                print(f"Rentang tanggal: {tanggal_mulai} - {tanggal_akhir}")

            # Jalankan proses
            hasil = jalankan_proses_lengkap(
                k_batas=k_batas,
                tanggal_mulai=tanggal_mulai if sumber == 'api' else None,
                tanggal_akhir=tanggal_akhir if sumber == 'api' else None
            )

            # Simpan hasil
            simpan_hasil(hasil)
            _hasil_terakhir = hasil

            # Kirim respons
            self._send_json({
                'status': 'berhasil',
                'hasil': hasil
            })

        except json.JSONDecodeError:
            self._send_error('Body request bukan JSON valid')
        except Exception as e:
            import traceback
            traceback.print_exc()
            self._send_error(f'Error saat pelatihan: {str(e)}', 500)

    def _handle_get_hasil(self):
        """
        GET /api/hasil
        Mengembalikan hasil terakhir dari cache atau file.
        """
        global _hasil_terakhir

        try:
            # Coba dari cache
            if _hasil_terakhir is not None:
                self._send_json(_hasil_terakhir)
                return

            # Coba dari file
            path_hasil = os.path.join(DIR_HASIL, 'hasil_lengkap.json')
            if os.path.exists(path_hasil):
                with open(path_hasil, 'r', encoding='utf-8') as f:
                    hasil = json.load(f)
                _hasil_terakhir = hasil
                self._send_json(hasil)
                return

            self._send_error('Belum ada hasil. Jalankan /api/latih terlebih dahulu.', 404)

        except Exception as e:
            self._send_error(f'Error membaca hasil: {str(e)}', 500)

    def _handle_cek_manual(self):
        """
        GET /api/cek-manual
        Menjalankan dan mengembalikan hasil cek manual (Bab IV 4.1).
        """
        try:
            # Cek apakah sudah ada file hasil
            path_cek = os.path.join(DIR_HASIL, 'cek_manual.json')
            if os.path.exists(path_cek):
                with open(path_cek, 'r', encoding='utf-8') as f:
                    hasil = json.load(f)
                self._send_json(hasil)
                return

            # Jalankan cek manual
            hasil = jalankan_cek_manual()
            self._send_json(hasil)

        except Exception as e:
            self._send_error(f'Error cek manual: {str(e)}', 500)

    def log_message(self, format, *args):
        """Override log message untuk format yang lebih rapi."""
        print(f"[{self.log_date_time_string()}] {args[0]}")


def run_server(host='127.0.0.1', port=8000):
    """Menjalankan server."""
    server_address = (host, port)
    httpd = HTTPServer(server_address, APIHandler)

    print(f"=" * 50)
    print(f"Server RBF Prediksi Kurs")
    print(f"=" * 50)
    print(f"Berjalan di http://{host}:{port}")
    print(f"\nEndpoints:")
    print(f"  GET  /api/status      - Cek status server")
    print(f"  GET  /api/data        - Ambil data kurs")
    print(f"  POST /api/latih       - Jalankan pelatihan")
    print(f"  GET  /api/hasil       - Ambil hasil terakhir")
    print(f"  GET  /api/cek-manual  - Hasil cek manual Bab IV")
    print(f"\nTekan Ctrl+C untuk berhenti.")
    print(f"=" * 50)

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
        httpd.server_close()


if __name__ == '__main__':
    run_server()
