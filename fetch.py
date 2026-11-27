#!/usr/bin/env python3
"""
Fetch monthly Gold & Silver prices from the World Bank "Pink Sheet"
(Commodity Price Data - Monthly) into data/gold.csv and data/silver.csv.

Source (scraped live to resolve the current release URL):
    https://www.worldbank.org/en/research/commodity-markets
Dataset license (and this repo's license): CC BY 4.0 - see LICENSE.

Usage:
    python3 fetch.py [--push]
Writes the CSVs and commits data/ locally; --push also runs `git push`.
"""
import datetime as dt
import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

M_NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
PAGE = 'https://www.worldbank.org/en/research/commodity-markets'
UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/124.0 Safari/537.36')
COMMODITIES = ('Silver', 'Gold')
MONTH_RE = re.compile(r'^(\d{4})M(\d{2})$')
ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'


def http_get(url: str) -> bytes:
    req = Request(url, headers={'User-Agent': UA})
    with urlopen(req, timeout=180) as resp:
        return resp.read()


def locate_monthly_xlsx_url() -> str:
    html = http_get(PAGE).decode('utf-8', errors='replace')
    urls = re.findall(r'https://[^"\']+CMO-Historical-Data-Monthly\.xlsx', html)
    if not urls:
        raise SystemExit('ERROR: no CMO-Historical-Data-Monthly.xlsx link found')
    return urls[0]


def cell_rows(sheet_xml: bytes, shared: list) -> list:
    root = ET.fromstring(sheet_xml)
    rows = []
    for row in root.iter(M_NS + 'row'):
        cells = {}
        for c in row.iter(M_NS + 'c'):
            val = c.find(M_NS + 'v')
            text = val.text if val is not None else ''
            if c.get('t') == 's':
                text = shared[int(text)] if text else ''
            col = re.match(r'([A-Z]+)', c.get('r')).group(1)
            cells[col] = (text or '').strip()
        rows.append((int(row.get('r')), cells))
    return rows


def parse_workbook(raw: bytes):
    """Return rows of the sheet that carries YYYYMmm monthly dates."""
    zf = zipfile.ZipFile(io.BytesIO(raw))
    shared = []
    if 'xl/sharedStrings.xml' in zf.namelist():
        ssroot = ET.fromstring(zf.read('xl/sharedStrings.xml'))
        shared = [''.join(t.text or '' for t in si.iter(M_NS + 't'))
                  for si in ssroot.findall(M_NS + 'si')]
    best = None  # (score, rows)
    for name in zf.namelist():
        if not (name.startswith('xl/worksheets/') and name.endswith('.xml')):
            continue
        rows = cell_rows(zf.read(name), shared)
        score = sum(1 for _, cells in rows if MONTH_RE.match(cells.get('A', '')))
        if score and (best is None or score > best[0]):
            best = (score, rows)
    if best is None:
        raise SystemExit('ERROR: no sheet with monthly (YYYYMmm) rows found')
    return best[1]


def locate_columns(rows) -> dict:
    for _, cells in rows[:10]:
        found = {name: col for col, name in cells.items() if name in COMMODITIES}
        if len(found) == len(COMMODITIES):
            return found
    raise SystemExit('ERROR: Gold/Silver header row not found')


def extract(rows, col: str) -> list:
    out = {}
    for _, cells in rows:
        m = MONTH_RE.match(cells.get('A', ''))
        if not m:
            continue
        try:
            out[f'{m.group(1)}-{m.group(2)}'] = float(cells.get(col, ''))
        except ValueError:
            continue  # "--", "", "NA"
    return sorted(out.items())


def write_csv(path: Path, series) -> None:
    with path.open('w', newline='') as fh:
        fh.write('date,usd_per_troy_oz\n')
        for date, value in series:
            fh.write(f'{date},{value:g}\n')


def commit_and_maybe_push(msg: str) -> None:
    subprocess.run(['git', 'add', 'data'], cwd=ROOT, check=False)
    status = subprocess.run(['git', 'status', '--porcelain', 'data'], cwd=ROOT,
                            capture_output=True, text=True)
    dirty = bool(status.stdout.strip())
    if dirty:
        subprocess.run(['git', 'commit', '-m', msg], cwd=ROOT, check=False)
        print(f'git: committed "{msg}"')
    else:
        print('git: no data changes')
    if dirty and '--push' in sys.argv:
        subprocess.run(['git', 'push'], cwd=ROOT, check=False)


def main() -> None:
    url = locate_monthly_xlsx_url()
    print(f'source: {url}')
    rows = parse_workbook(http_get(url))
    header_rn = next(rn for rn, cells in rows
                     if any(v in COMMODITIES for v in cells.values()))
    cols = locate_columns(rows)
    unit_row = next(cells for rn, cells in rows if rn > header_rn)
    for name, col in cols.items():
        series = extract(rows, col)
        write_csv(DATA / f'{name.lower()}.csv', series)
        print(f'{name.lower()}.csv: {len(series)} rows, first {series[0]}, '
              f'last {series[-1]}, unit "{unit_row.get(col, "?")}"')
    commit_and_maybe_push(f'data: update {dt.datetime.now(dt.timezone.utc):%Y-%m-%d}')


if __name__ == '__main__':
    main()
