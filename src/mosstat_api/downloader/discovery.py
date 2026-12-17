from dataclasses import dataclass
from pathlib import PurePosixPath
from urllib.parse import urljoin, urlparse, unquote
import httpx
from bs4 import BeautifulSoup
from mosstat_api.sources import SourceConfig
from mosstat_api.downloader.download import _validate_source_url

class SourceDiscoveryError(RuntimeError):
    pass

@dataclass(frozen=True, slots=True)
class FileCandidate:
    title: str
    url: str
    score: int

def _normalize_text(value):
    return " ".join(unquote(value).casefold().replace("ё", "е").split())

def extract_file_candidates(html: str, page_url: str, keywords: tuple[str, ...]):
    candidates, seen = [], set()
    for link in BeautifulSoup(html, "lxml").select("a[href]"):
        url = urljoin(page_url, link["href"])
        if url in seen or PurePosixPath(urlparse(url).path).suffix.lower() not in {".csv", ".xls", ".xlsx"}:
            continue
        if urlparse(url).hostname != "77.rosstat.gov.ru":
            continue
        seen.add(url)
        title = " ".join(link.stripped_strings) or unquote(PurePosixPath(urlparse(url).path).name)
        searchable = _normalize_text(title + " " + url)
        score = sum(_normalize_text(keyword) in searchable for keyword in keywords)
        candidates.append(FileCandidate(title, url, score))
    return sorted(candidates, key=lambda candidate: (-candidate.score, candidate.title.casefold()))

def discover_source_files(source: SourceConfig):
    _validate_source_url(source.page_url)
    try:
        response = httpx.get(source.page_url, timeout=30, follow_redirects=False, headers={"User-Agent":"mosstat-mvp/0.2"})
        response.raise_for_status()
    except httpx.HTTPError as error:
        raise SourceDiscoveryError(f"Не удалось загрузить страницу {source.page_url}: {error}") from error
    return extract_file_candidates(response.text, source.page_url, source.keywords)
