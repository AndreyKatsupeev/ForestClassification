"""Веб-скрапинг справочника wilderness areas UCI; не новые признаки модели."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import httpx
from bs4 import BeautifulSoup
from src.feature_store import connect, migrate

URL = 'https://archive.ics.uci.edu/dataset/31/covertype'


def parse_areas(html):
    text = BeautifulSoup(html, 'html.parser').get_text(' ', strip=True)
    pairs = re.findall(r'(Rawah|Neota|Comanche Peak|Cache la Poudre)\s*\(area\s*([1-4])\)', text)
    areas = {int(number): name for name, number in pairs}
    if set(areas) != {1, 2, 3, 4} or len(set(areas.values())) != 4:
        raise ValueError('Страница UCI изменилась: не найдены четыре wilderness areas')
    return areas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--html', type=Path, help='Локальный снимок UCI для воспроизводимости')
    args = parser.parse_args()
    if args.html:
        html = args.html.read_bytes()
    else:
        response = httpx.get(URL, follow_redirects=True, timeout=30)
        response.raise_for_status()
        html = response.content
    areas = parse_areas(html)
    digest = hashlib.sha256(html).hexdigest()
    fetched_at = datetime.now(timezone.utc)
    destination = Path('data/external'); destination.mkdir(parents=True, exist_ok=True)
    (destination / 'uci_covertype.html').write_bytes(html)
    metadata = {'source_url': URL, 'fetched_at': fetched_at.isoformat(),
                'sha256': digest, 'areas': areas}
    (destination / 'uci_metadata.json').write_text(json.dumps(metadata, indent=2))
    with connect() as conn:
        migrate(conn)
        for area_id, name in areas.items():
            conn.execute('''INSERT INTO enrichment.wilderness_areas VALUES (%s,%s,%s,%s,%s)
             ON CONFLICT(area_id) DO UPDATE SET name=EXCLUDED.name, source_url=EXCLUDED.source_url,
              fetched_at=EXCLUDED.fetched_at, source_sha256=EXCLUDED.source_sha256''',
             (area_id, name, URL, fetched_at, digest))
    print(json.dumps(metadata))

if __name__ == '__main__':
    main()
