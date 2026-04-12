from app.scrapers.base import BaseScraper

# NOTE: CSS selectors below are best-effort approximations of DriveThruRPG's
# site structure. They need adjustment based on the actual DOM at scraping time.

BASE_URL = "https://www.drivethrurpg.com"
SALE_URL = f"{BASE_URL}/browse.php?filters=0_0_0_0_0_0_0_0&onsale=true&sort=4a"


def _parse_price(text: str) -> float:
    """Parse a price string like '$29.99' or 'USD 29.99' into a float."""
    cleaned = (
        text.replace("$", "")
        .replace("USD", "")
        .replace(",", "")
        .strip()
    )
    return float(cleaned)


class DriveThruRPGScraper(BaseScraper):
    @property
    def store_name(self) -> str:
        return "drivethrurpg"

    async def scrape_deals(self) -> list[dict]:
        deals: list[dict] = []
        page = 1

        while True:
            url = f"{SALE_URL}&page={page}" if page > 1 else SALE_URL
            self.logger.info("Fetching %s", url)

            try:
                soup = await self._fetch_page(url)
            except Exception:
                self.logger.exception("Failed to fetch page %d", page)
                break

            # NOTE: Selector needs adjustment based on actual site structure
            product_cards = soup.select(
                ".product-listing, .product_row, .card-product"
            )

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

            # NOTE: Pagination selector needs adjustment
            next_link = soup.select_one(
                "a.next-page, .pagination .next a, a[rel='next']"
            )
            if not next_link:
                break
            page += 1

        self.logger.info("Scraped %d raw deals from DriveThruRPG", len(deals))
        return deals

    def _parse_card(self, card) -> dict | None:
        # NOTE: All selectors below need adjustment based on actual site structure

        # Title
        title_el = card.select_one(
            ".product-title a, .product_title a, h4 a, .card-title a"
        )
        if not title_el:
            return None
        title = title_el.get_text(strip=True)

        # URL
        url = title_el.get("href", "")
        if url and not url.startswith("http"):
            url = BASE_URL + url

        # Image
        img_el = card.select_one(
            "img.product-image, .product-thumb img, .card-img img, img"
        )
        image_url = img_el.get("src") or img_el.get("data-src") if img_el else None

        # Prices
        original_price_el = card.select_one(
            ".regular-price, .original-price, del, .price-old"
        )
        deal_price_el = card.select_one(
            ".sale-price, .current-price, .price-new, .price"
        )

        if not original_price_el or not deal_price_el:
            return None

        original_price = _parse_price(original_price_el.get_text())
        deal_price = _parse_price(deal_price_el.get_text())

        if original_price <= 0 or deal_price <= 0 or deal_price >= original_price:
            return None

        # Description
        desc_el = card.select_one(
            ".product-description, .product-blurb, .card-text"
        )
        description = desc_el.get_text(strip=True) if desc_el else ""

        # Language tags
        tag_els = card.select(".tag, .badge, .product-tag, .language-tag")
        tags = [el.get_text(strip=True) for el in tag_els]

        return {
            "title": title,
            "description": description,
            "original_price": original_price,
            "deal_price": deal_price,
            "url": url,
            "image_url": image_url,
            "tags": tags,
        }
