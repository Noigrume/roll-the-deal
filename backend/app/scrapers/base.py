from abc import ABC, abstractmethod
from dataclasses import dataclass
import httpx
from bs4 import BeautifulSoup
import logging


@dataclass
class ScrapedDeal:
    title: str
    description: str
    original_price: float
    deal_price: float
    discount_percent: int
    url: str
    image_url: str | None
    store: str
    language: str
    universe_type: str
    condition: str  # "new" or "used"
    available: bool


class BaseScraper(ABC):
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={"User-Agent": "BigDeal/1.0 (RPG Deal Aggregator)"},
            follow_redirects=True,
        )

    @property
    @abstractmethod
    def store_name(self) -> str: ...

    @abstractmethod
    async def scrape_deals(self) -> list[dict]: ...

    async def _fetch_page(self, url: str) -> BeautifulSoup:
        response = await self.client.get(url)
        response.raise_for_status()
        return BeautifulSoup(response.text, "lxml")

    async def close(self):
        await self.client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()
