from app.scrapers.base import BaseScraper

BASE_URL = "https://www.philibertnet.com"
PROMO_URL = f"{BASE_URL}/fr/392-jeux-de-role/s-42/en_stock-oui/en_promotion-oui"
SEARCH_URL = f"{BASE_URL}/fr/recherche"


def _parse_price(text: str) -> float:
    """Parse a price string like '29,90 €' or '19,95 EUR' into a float."""
    cleaned = (
        text.replace("\u202f", "")
        .replace("\xa0", "")
        .replace("€", "")
        .replace("EUR", "")
        .strip()
    )
    cleaned = cleaned.replace(",", ".")
    return float(cleaned)


class PhilibertScraper(BaseScraper):
    @property
    def store_name(self) -> str:
        return "philibert"

    async def scrape_deals(self) -> list[dict]:
        deals: list[dict] = []
        page = 1

        while True:
            url = f"{PROMO_URL}?p={page}" if page > 1 else PROMO_URL
            self.logger.info("Fetching %s", url)

            try:
                soup = await self._fetch_page(url)
            except Exception:
                self.logger.exception("Failed to fetch page %d", page)
                break

            product_cards = soup.select("li.ajax_block_product")

            if not product_cards:
                break

            for card in product_cards:
                try:
                    raw = self._parse_card(card)
                    if raw:
                        deals.append(raw)
                except Exception:
                    self.logger.exception("Failed to parse product card, skipping")
                    continue

            next_link = soup.select_one("a.next, li.pagination_next a")
            if not next_link:
                break
            page += 1

        self.logger.info("Scraped %d raw deals from Philibert", len(deals))
        return deals

    def _parse_card(self, card) -> dict | None:
        # Title + URL
        title_el = card.select_one("p.s_title_block a")
        if not title_el:
            return None
        title = title_el.get_text(strip=True)
        url = title_el.get("href", "")
        if url and not url.startswith("http"):
            url = BASE_URL + url

        # Image
        img_el = card.select_one(".product_img_link img")
        image_url = None
        if img_el:
            image_url = img_el.get("src") or img_el.get("data-src")

        # Prices
        original_price_el = card.select_one("span.old-price.product-price")
        deal_price_el = card.select_one("p.price_container span.price")

        if not original_price_el or not deal_price_el:
            return None

        original_price = _parse_price(original_price_el.get_text())
        deal_price = _parse_price(deal_price_el.get_text())

        if original_price <= 0 or deal_price <= 0 or deal_price >= original_price:
            return None

        return {
            "title": title,
            "description": "",
            "original_price": original_price,
            "deal_price": deal_price,
            "url": url,
            "image_url": image_url,
            "available": True,
        }

    async def search_product(self, query: str) -> list[dict]:
        """Search Philibert for products matching query."""
        url = f"{SEARCH_URL}?search_query={query}&orderby=relevance"
        self.logger.info("Searching Philibert: %s", url)

        try:
            soup = await self._fetch_page(url)
        except Exception:
            self.logger.exception("Failed to search Philibert for '%s'", query)
            return []

        results: list[dict] = []
        for card in soup.select("li.ajax_block_product"):
            try:
                raw = self._parse_card(card)
                if raw:
                    results.append(raw)
            except Exception:
                continue

        self.logger.info("Search '%s' found %d products", query, len(results))
        return results
