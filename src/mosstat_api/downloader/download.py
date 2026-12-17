from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
import time
from urllib.parse import unquote, urlparse
import httpx
from mosstat_api.sources import SourceConfig

ALLOWED_HOSTS = {"77.rosstat.gov.ru"}
MAX_BYTES = 50 * 1024 * 1024

class DownloadError(RuntimeError):
    pass

@dataclass(frozen=True, slots=True)
class DownloadResult:
    dataset_code: str
    source_url: str
    path: str
    sha256: str
    size_bytes: int
    downloaded_at: str
    reused: bool

def _validate_source_url(url: str):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS or parsed.port not in (None, 443) or parsed.username:
        raise DownloadError("Разрешён только HTTPS на официальном домене Мосстата")

def _safe_filename(url: str):
    name = Path(unquote(urlparse(url).path)).name
    return re.sub(r"[^\w.() -]", "_", name).strip(" .")[:180] or "source.xlsx"

def download_source(source: SourceConfig, raw_data_dir: Path):
    if not source.file_url:
        from mosstat_api.downloader.discovery import discover_source_files
        candidates = [c for c in discover_source_files(source) if c.score == len(source.keywords)]
        if len(candidates) != 1:
            raise DownloadError("Неоднозначный источник: выберите точную ссылку через discover_sources и --url")
        source = replace(source, file_url=candidates[0].url)
    _validate_source_url(source.file_url)
    now = datetime.now(UTC)
    destination = raw_data_dir / source.code / now.strftime("%Y-%m-%d")
    destination.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        temporary = None
        try:
            with httpx.stream("GET", source.file_url, follow_redirects=False, timeout=httpx.Timeout(180, connect=30), headers={"User-Agent":"mosstat-mvp/0.2"}) as response:
                response.raise_for_status()
                if "text/html" in response.headers.get("content-type", "").lower():
                    raise DownloadError("Источник вернул HTML вместо файла")
                digest, size = sha256(), 0
                with NamedTemporaryFile(dir=destination, prefix=".download-", delete=False) as stream:
                    temporary = Path(stream.name)
                    for chunk in response.iter_bytes(65536):
                        size += len(chunk)
                        if size > MAX_BYTES:
                            raise DownloadError("Файл превышает лимит 50 MiB")
                        digest.update(chunk)
                        stream.write(chunk)
            if not size:
                raise DownloadError("Пустой файл")
            checksum = digest.hexdigest()
            target = destination / (checksum[:12] + "-" + _safe_filename(source.file_url))
            reused = target.exists()
            if reused:
                temporary.unlink()
            else:
                temporary.replace(target)
            result = DownloadResult(source.code, source.file_url, str(target), checksum, size, now.isoformat(), reused)
            metadata = target.with_suffix(target.suffix + ".json")
            pending = metadata.with_suffix(".json.tmp")
            pending.write_text(json.dumps(asdict(result), ensure_ascii=False, indent=2), encoding="utf-8")
            pending.replace(metadata)
            return result
        except httpx.HTTPError as error:
            if attempt == 2:
                raise DownloadError(f"Ошибка скачивания: {error}") from error
            time.sleep(attempt + 1)
        except OSError as error:
            raise DownloadError(f"Ошибка сохранения: {error}") from error
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
