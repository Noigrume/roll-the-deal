"""Normalizes raw scraped data into ScrapedDeal objects."""

from app.scrapers.base import ScrapedDeal

LANGUAGE_HINTS_FR = ["français", "french", "vf", " fr"]
LANGUAGE_HINTS_EN = ["english", "anglais", "vo", " en"]

UNIVERSE_KEYWORDS: dict[str, list[str]] = {
    "fantasy": ["d&d", "donjons", "dragons", "dungeons", "pathfinder", "fantasy", "warhammer fantasy", "osr"],
    "sci-fi": ["star wars", "traveller", "starfinder", "shadowrun", "cyberpunk", "sci-fi"],
    "horror": ["cthulhu", "vampire", "horror", "horreur", "alien", "delta green"],
    "generic": ["gurps", "savage worlds", "fate", "powered by the apocalypse", "pbta"],
}


def _detect_language_from_text(text: str, default: str = "fr") -> str:
    lower = text.lower()
    for hint in LANGUAGE_HINTS_FR:
        if hint in lower:
            return "fr"
    for hint in LANGUAGE_HINTS_EN:
        if hint in lower:
            return "en"
    return default


def _detect_universe(text: str) -> str:
    lower = text.lower()
    for universe, keywords in UNIVERSE_KEYWORDS.items():
        for kw in keywords:
            if kw in lower:
                return universe
    return "other"


class DealNormalizer:
    def normalize(self, store: str, raw_item: dict) -> ScrapedDeal | None:
        method = getattr(self, f"_normalize_{store}", None)
        if method is None:
            return None
        return method(raw_item)

    def _normalize_philibert(self, raw: dict) -> ScrapedDeal | None:
        title = raw.get("title")
        url = raw.get("url")
        original_price = raw.get("original_price")
        deal_price = raw.get("deal_price")

        if not title or not url or not original_price or not deal_price:
            return None
        if original_price <= 0 or deal_price <= 0 or deal_price >= original_price:
            return None

        description = raw.get("description", "")
        combined_text = f"{title} {description}"

        return ScrapedDeal(
            title=title,
            description=description,
            original_price=original_price,
            deal_price=deal_price,
            discount_percent=round((1 - deal_price / original_price) * 100),
            url=url,
            image_url=raw.get("image_url"),
            store="philibert",
            language=_detect_language_from_text(combined_text, default="fr"),
            universe_type=_detect_universe(combined_text),
            condition="new",
            available=raw.get("available", True),
        )

    def _normalize_ludum(self, raw: dict) -> ScrapedDeal | None:
        title = raw.get("title")
        url = raw.get("url")
        original_price = raw.get("original_price")
        deal_price = raw.get("deal_price")

        if not title or not url or not original_price or not deal_price:
            return None
        if original_price <= 0 or deal_price <= 0 or deal_price >= original_price:
            return None

        description = raw.get("description", "")
        combined_text = f"{title} {description}"

        return ScrapedDeal(
            title=title,
            description=description,
            original_price=original_price,
            deal_price=deal_price,
            discount_percent=round((1 - deal_price / original_price) * 100),
            url=url,
            image_url=raw.get("image_url"),
            store="ludum",
            language=_detect_language_from_text(combined_text, default="fr"),
            universe_type=_detect_universe(combined_text),
            condition="new",
            available=raw.get("available", True),
        )

