from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class SourceConfig:
    code: str
    name: str
    page_url: str
    file_url: str
    keywords: tuple[str, ...]
    unit: str = ""

SOURCES = (
    SourceConfig("consumer_price_index", "Индекс потребительских цен", "https://77.rosstat.gov.ru/folder/64640", "", ("индекс", "потребительских", "цен"), "%"),
    SourceConfig("population_income", "Денежные доходы населения Москвы", "https://77.rosstat.gov.ru/folder/64641", "", ("денежные", "доходы", "населения"), "руб."),
    SourceConfig("poverty_rate", "Доля населения за границей бедности", "https://77.rosstat.gov.ru/folder/64641", "", ("доля", "населения", "бедности"), "%"),
    SourceConfig("disease_incidence", "Заболеваемость по классам болезней", "https://77.rosstat.gov.ru/folder/64643", "", ("заболеваемость", "классам", "болезней"), "случаев"),
    SourceConfig("medical_staff", "Численность медицинских кадров", "https://77.rosstat.gov.ru/folder/64643", "", ("численность", "медицинских", "кадров"), "человек"),
)
SOURCES_BY_CODE = {source.code: source for source in SOURCES}
