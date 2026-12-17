from mosstat_api.downloader.discovery import SourceDiscoveryError, discover_source_files
from mosstat_api.sources import SOURCES

def main():
    failed = False
    for source in SOURCES:
        print(f"\n{source.code}: {source.name}\n{source.page_url}")
        try:
            candidates = discover_source_files(source)
            for candidate in candidates[:10]:
                print(f"[{candidate.score}] {candidate.title}\n{candidate.url}")
            if not candidates:
                print("Файлы не найдены")
        except SourceDiscoveryError as error:
            failed = True
            print(error)
    if failed:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
