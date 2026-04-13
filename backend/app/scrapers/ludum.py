from app.scrapers.base import BaseScraper

BASE_URL = "https://www.ludum.fr"
PROMO_URL = (
    f"{BASE_URL}/35-promotions"
    "?types-de-produit=kit-initiation,livre-de-base,livre-jeu,scenario-campagne"
)
AJAX_PARAMS = {"resultsPerPage": "999", "ajax": "1", "action": "products"}


class LudumScraper(BaseScraper):
    @property
    def store_name(self) -> str:
        return "ludum"

    async def scrape_deals(self) -> list[dict]:
        self.logger.info("Fetching Ludum promotions via JSON API")

        try:
            resp = await self.client.get(PROMO_URL, params=AJAX_PARAMS)
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            self.logger.exception("Failed to fetch Ludum promotions")
            return []

        products = data.get("products", [])
        deals: list[dict] = []

        for p in products:
            if not p.get("has_discount"):
                continue

            original_price = p.get("regular_price_amount")
            deal_price = p.get("price_amount")
            if not original_price or not deal_price:
                continue
            if original_price <= 0 or deal_price <= 0 or deal_price >= original_price:
                continue

            # Extract image URL
            image_url = None
            cover = p.get("cover")
            if cover and isinstance(cover, dict):
                medium = cover.get("medium")
                if medium and isinstance(medium, dict):
                    image_url = medium.get("url")

            deals.append({
                "title": p.get("name", ""),
                "description": p.get("description_short", ""),
                "original_price": float(original_price),
                "deal_price": float(deal_price),
                "url": p.get("url", ""),
                "image_url": image_url,
                "available": True,
            })

        self.logger.info("Scraped %d deals from Ludum", len(deals))
        return deals
