"""
Modul untuk mengambil data kurs dari file Excel (Lampiran 2) atau API BI.
"""

import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime
import csv
import os
import urllib.request
import urllib.parse
import ssl


def baca_excel_lampiran(path_excel):
    """
    Membaca data kurs dari file Excel Lampiran 2 menggunakan zipfile + xml.etree.

    Returns:
        list of dict dengan keys 'tanggal' (datetime) dan 'kurs_jual' (float)
    """
    with zipfile.ZipFile(path_excel, 'r') as z:
        # Baca shared strings
        ss_xml = z.read('xl/sharedStrings.xml')
        ss_root = ET.fromstring(ss_xml)
        ns = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        shared_strings = []
        for si in ss_root.findall('.//main:si', ns):
            t = si.find('.//main:t', ns)
            if t is not None and t.text:
                shared_strings.append(t.text)
            else:
                shared_strings.append('')

        # Baca sheet
        sheet_xml = z.read('xl/worksheets/sheet1.xml')
        sheet_root = ET.fromstring(sheet_xml)

        rows = sheet_root.findall('.//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row')

        data = []
        for row in rows[2:]:  # Skip header
            cells = row.findall('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c')
            row_dict = {}
            for cell in cells:
                cell_ref = cell.get('r', '')
                col = ''.join(c for c in cell_ref if c.isalpha())
                cell_type = cell.get('t', '')
                v = cell.find('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v')
                if v is not None and v.text:
                    if cell_type == 's':
                        idx = int(v.text)
                        val = shared_strings[idx] if idx < len(shared_strings) else v.text
                    else:
                        val = v.text
                    row_dict[col] = val

            if 'D' in row_dict and 'F' in row_dict:
                kurs_jual = float(row_dict['D'])
                tanggal_str = row_dict['F']
                # Parse: "10/12/2026 12:00:00 AM" -> MM/DD/YYYY
                date_part = tanggal_str.split()[0]
                month, day, year = date_part.split('/')
                tanggal = datetime(int(year), int(month), int(day))
                data.append({'tanggal': tanggal, 'kurs_jual': kurs_jual})

    # Urutkan dari terlama ke terbaru
    data.sort(key=lambda x: x['tanggal'])
    return data


def ambil_dari_api_bi_resmi(start_date, end_date, mata_uang='USD'):
    """
    Mengambil data dari API resmi Bank Indonesia (bi.go.id).
    Hanya mengembalikan hari kerja (trading days).

    Args:
        start_date: string "YYYY-MM-DD"
        end_date: string "YYYY-MM-DD"
        mata_uang: kode mata uang (USD, EUR, GBP, JPY, dll)

    Returns:
        list of dict dengan 'tanggal' dan 'kurs_jual', atau None jika gagal
    """
    import re

    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    url = f"https://www.bi.go.id/biwebservice/wskursbi.asmx/getSubKursLokal3?mts={mata_uang}&startdate={start_date}&enddate={end_date}"
    print(f"Mengambil data dari API BI resmi: {mata_uang} {start_date} s/d {end_date}")

    try:
        req = urllib.request.Request(url)
        req.add_header('User-Agent', 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)')

        with urllib.request.urlopen(req, timeout=60, context=ssl_context) as response:
            xml_data = response.read().decode('utf-8')

            # Parse XML untuk ekstrak data
            all_data = []

            # Cari semua <Table> entries
            table_pattern = r'<Table[^>]*>(.*?)</Table>'
            tables = re.findall(table_pattern, xml_data, re.DOTALL)

            for table in tables:
                # Ekstrak kurs jual
                jual_match = re.search(r'<jual_subkurslokal>([0-9.]+)</jual_subkurslokal>', table)
                # Ekstrak tanggal
                tgl_match = re.search(r'<tgl_subkurslokal>([^<]+)</tgl_subkurslokal>', table)

                if jual_match and tgl_match:
                    kurs_jual = float(jual_match.group(1))
                    # Format: 2021-01-11T00:00:00+07:00
                    tgl_str = tgl_match.group(1)[:10]  # Ambil YYYY-MM-DD saja
                    tanggal = datetime.strptime(tgl_str, '%Y-%m-%d')
                    all_data.append({'tanggal': tanggal, 'kurs_jual': kurs_jual})

            # Urutkan dari terlama ke terbaru
            all_data.sort(key=lambda x: x['tanggal'])
            print(f"Total {len(all_data)} data dari API BI resmi")
            return all_data

    except Exception as e:
        print(f"Error mengambil data dari API BI: {e}")
        return None


def ambil_dari_api_bi(start_date, end_date, mata_uang='USD'):
    """
    Mengambil data dari API Indonesia (apiindonesia.id) untuk kurs BI.
    API memiliki limit 366 hari per request, jadi dipecah per tahun.

    Args:
        start_date: string "YYYY-MM-DD"
        end_date: string "YYYY-MM-DD"
        mata_uang: kode mata uang (USD, EUR, GBP, JPY, dll)

    Returns:
        list of dict dengan 'tanggal' dan 'kurs_jual', atau None jika gagal
    """
    import json
    from datetime import timedelta

    # Baca API key
    api_key_path = os.path.expanduser("~/.apiindonesia_key")
    if not os.path.exists(api_key_path):
        print("API key tidak ditemukan di ~/.apiindonesia_key")
        return None

    with open(api_key_path, 'r') as f:
        api_key = f.read().strip()

    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    # Parse dates
    start = datetime.strptime(start_date, '%Y-%m-%d')
    end = datetime.strptime(end_date, '%Y-%m-%d')

    # Split into chunks of max 365 days
    all_data = []
    chunk_start = start

    while chunk_start < end:
        chunk_end = min(chunk_start + timedelta(days=365), end)
        chunk_start_str = chunk_start.strftime('%Y-%m-%d')
        chunk_end_str = chunk_end.strftime('%Y-%m-%d')

        print(f"Mengambil data API: {mata_uang}/IDR {chunk_start_str} s/d {chunk_end_str}")

        # Gunakan endpoint kurs/history yang support multi-currency
        url = f"https://use.apiindonesia.id/api/v1/kurs/history?base={mata_uang}&target=IDR&start={chunk_start_str}&end={chunk_end_str}"

        try:
            req = urllib.request.Request(url)
            req.add_header('x-api-key', api_key)
            req.add_header('User-Agent', 'Mozilla/5.0')

            with urllib.request.urlopen(req, timeout=30, context=ssl_context) as response:
                json_data = response.read().decode('utf-8')
                result = json.loads(json_data)

                if result.get('success') and result.get('data'):
                    for item in result['data']:
                        tanggal = datetime.strptime(item['date'], '%Y-%m-%d')
                        kurs_jual = float(item['rate'])
                        all_data.append({'tanggal': tanggal, 'kurs_jual': kurs_jual})
                else:
                    print(f"Chunk {chunk_start_str}-{chunk_end_str} tidak ada data: {result}")

        except Exception as e:
            print(f"Error chunk {chunk_start_str}-{chunk_end_str}: {e}")

        chunk_start = chunk_end + timedelta(days=1)

    if not all_data:
        print("Tidak ada data dari API")
        return None

    # Urutkan dan hapus duplikat
    all_data.sort(key=lambda x: x['tanggal'])
    seen = set()
    unique_data = []
    for d in all_data:
        key = d['tanggal'].strftime('%Y-%m-%d')
        if key not in seen:
            seen.add(key)
            unique_data.append(d)

    print(f"Total {len(unique_data)} data dari API")
    return unique_data


def simpan_ke_csv(data, path_csv):
    """
    Menyimpan data ke file CSV.

    Args:
        data: list of dict dengan 'tanggal' dan 'kurs_jual'
        path_csv: path file output
    """
    os.makedirs(os.path.dirname(path_csv), exist_ok=True)

    with open(path_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['tanggal', 'kurs_jual'])
        for d in data:
            tanggal_str = d['tanggal'].strftime('%Y-%m-%d')
            writer.writerow([tanggal_str, f"{d['kurs_jual']:.2f}"])


def baca_dari_csv(path_csv):
    """
    Membaca data dari file CSV cache.

    Returns:
        list of dict dengan 'tanggal' dan 'kurs_jual'
    """
    data = []
    with open(path_csv, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            tanggal = datetime.strptime(row['tanggal'], '%Y-%m-%d')
            kurs_jual = float(row['kurs_jual'])
            data.append({'tanggal': tanggal, 'kurs_jual': kurs_jual})
    return data


def muat_data_penelitian(path_excel, path_csv_cache):
    """
    Memuat data kurs. Prioritas: CSV, lalu Excel.

    Returns:
        list of dict dengan 'tanggal' dan 'kurs_jual'
    """
    # Coba baca dari CSV (dataset terbaru dari API)
    if os.path.exists(path_csv_cache):
        try:
            data = baca_dari_csv(path_csv_cache)
            if len(data) > 0:
                return data
        except:
            pass

    # Fallback: baca dari Excel (data penelitian asli)
    data = baca_excel_lampiran(path_excel)

    # Filter periode penelitian
    start = datetime(2023, 10, 12)
    end = datetime(2026, 10, 12)
    data = [d for d in data if start <= d['tanggal'] <= end]

    return data


def validasi_data(data, strict=False):
    """
    Memvalidasi data. Jika strict=True, cek sesuai spesifikasi makalah.

    Returns:
        dict dengan status validasi
    """
    if not data:
        return {
            'jumlah': 0,
            'jumlah_valid': False,
            'tanggal_pertama': None,
            'tanggal_terakhir': None,
            'kurs_pertama': None,
            'kurs_terakhir': None,
            'semua_valid': False
        }

    hasil = {
        'jumlah': len(data),
        'tanggal_pertama': data[0]['tanggal'].strftime('%d/%m/%Y'),
        'tanggal_terakhir': data[-1]['tanggal'].strftime('%d/%m/%Y'),
        'kurs_pertama': data[0]['kurs_jual'],
        'kurs_terakhir': data[-1]['kurs_jual'],
    }

    if strict:
        # Validasi ketat sesuai makalah
        hasil['jumlah_valid'] = len(data) == 714
        hasil['tanggal_pertama_valid'] = data[0]['tanggal'] == datetime(2023, 10, 12)
        hasil['tanggal_terakhir_valid'] = data[-1]['tanggal'] == datetime(2026, 10, 12)
        hasil['kurs_pertama_valid'] = abs(data[0]['kurs_jual'] - 15788.55) < 0.01
        hasil['kurs_terakhir_valid'] = abs(data[-1]['kurs_jual'] - 17973.42) < 0.01
        hasil['semua_valid'] = all([
            hasil['jumlah_valid'],
            hasil['tanggal_pertama_valid'],
            hasil['tanggal_terakhir_valid'],
            hasil['kurs_pertama_valid'],
            hasil['kurs_terakhir_valid']
        ])
    else:
        # Validasi longgar untuk data API
        hasil['jumlah_valid'] = len(data) >= 10  # Minimal 10 data
        hasil['semua_valid'] = hasil['jumlah_valid']

    return hasil
