import argparse
from mosstat_api.config import settings
from mosstat_api.downloader.download import DownloadError, download_source
from mosstat_api.downloader.discovery import SourceDiscoveryError
from mosstat_api.sources import SOURCES, SOURCES_BY_CODE

def main():
    parser = argparse.ArgumentParser(description="Скачать исходные файлы Мосстата")
    parser.add_argument("dataset_code", nargs="?", choices=tuple(SOURCES_BY_CODE))
    args = parser.parse_args()
    failed = False
    for source in ((SOURCES_BY_CODE[args.dataset_code],) if args.dataset_code else SOURCES):
        try:
            result = download_source(source, settings.raw_data_dir)
            print(f"{source.code}: {result.path} · SHA-256 {result.sha256}")
        except (DownloadError, SourceDiscoveryError) as error:
            failed = True
            print(f"{source.code}: {error}")
    if failed:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
