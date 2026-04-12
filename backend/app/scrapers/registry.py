from typing import Type

from app.scrapers.base import BaseScraper


class ScraperRegistry:
    _instance: "ScraperRegistry | None" = None
    _scrapers: dict[str, Type[BaseScraper]]

    def __new__(cls) -> "ScraperRegistry":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._scrapers = {}
        return cls._instance

    def register(self, scraper_class: Type[BaseScraper]) -> Type[BaseScraper]:
        """Register a scraper class. Can be used as a decorator."""
        # Instantiate temporarily to read store_name property
        name = scraper_class.__name__
        self._scrapers[name] = scraper_class
        return scraper_class

    def get_all_scrapers(self) -> list[BaseScraper]:
        """Return fresh instances of all registered scrapers."""
        return [cls() for cls in self._scrapers.values()]


registry = ScraperRegistry()

# Auto-register scrapers
from app.scrapers.philibert import PhilibertScraper  # noqa: E402
from app.scrapers.drivethrurpg import DriveThruRPGScraper  # noqa: E402

registry.register(PhilibertScraper)
registry.register(DriveThruRPGScraper)
