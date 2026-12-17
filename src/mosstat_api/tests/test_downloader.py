import pytest
from mosstat_api.downloader.discovery import extract_file_candidates
from mosstat_api.downloader.download import DownloadError, _validate_source_url, _safe_filename

def test_official_links_only():
    html = '''<a href="/storage/доходы.xlsx">Денежные доходы населения</a>
    <a href="https://example.com/доходы.xlsx">Денежные доходы населения</a>
    <a href="/storage/доходы.xlsx">Дубликат</a>'''
    candidates = extract_file_candidates(html, 'https://77.rosstat.gov.ru/folder/64641', ('денежные','доходы','населения'))
    assert len(candidates) == 1 and candidates[0].score == 3

@pytest.mark.parametrize('url', ['http://77.rosstat.gov.ru/a.xlsx','https://example.com/a.xlsx','https://77.rosstat.gov.ru:8443/a.xlsx','https://user@77.rosstat.gov.ru/a.xlsx'])
def test_reject_unsafe_urls(url):
    with pytest.raises(DownloadError):
        _validate_source_url(url)

def test_safe_filename():
    assert _safe_filename('https://77.rosstat.gov.ru/storage/Доходы.xlsx') == 'Доходы.xlsx'
