import argparse
from dataclasses import replace
import json
from pathlib import Path
from mosstat_api.config import settings
from mosstat_api.models import SessionLocal
from mosstat_api.service import import_file
from mosstat_api.sources import SOURCES_BY_CODE

def main():
    parser = argparse.ArgumentParser(description="Import Moscow statistics")
    parser.add_argument("dataset", choices=list(SOURCES_BY_CODE))
    parser.add_argument("--file", type=Path)
    parser.add_argument("--url", help="Exact official file URL; otherwise discover candidates")
    parser.add_argument("--unit", help="Required for Excel: exact measurement unit from sheet heading")
    parser.add_argument("--category", help="Required for monthly Excel: indicator and comparison base")
    args = parser.parse_args()
    source = SOURCES_BY_CODE[args.dataset]
    url = args.url or "local file"
    path = args.file
    if path is None:
        from mosstat_api.downloader.discovery import discover_source_files
        from mosstat_api.downloader.download import download_source
        if not args.url:
            candidates = discover_source_files(source)
            candidates = [candidate for candidate in candidates if candidate.score == len(source.keywords)]
            if len(candidates) != 1:
                parser.error("Source is ambiguous: use discover_sources and pass an exact --url")
            url = candidates[0].url
        downloaded = download_source(replace(source, file_url=url), settings.raw_data_dir)
        path = Path(downloaded.path)
    with SessionLocal() as session:
        print(json.dumps(import_file(session, path, args.dataset, url, args.unit, args.category), ensure_ascii=False))

if __name__ == "__main__":
    main()
