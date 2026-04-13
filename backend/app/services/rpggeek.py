import logging
import xml.etree.ElementTree as ET

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

SEARCH_URL = "https://boardgamegeek.com/xmlapi2/search"
THING_URL = "https://boardgamegeek.com/xmlapi2/thing"


def _bgg_headers() -> dict[str, str]:
    token = get_settings().BGG_API_TOKEN
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


async def search_rpg(query: str) -> list[dict]:
    """Search RPGGeek for rpgitems matching query."""
    async with httpx.AsyncClient(timeout=15, headers=_bgg_headers()) as client:
        resp = await client.get(
            SEARCH_URL, params={"query": query, "type": "rpgitem"}
        )
        resp.raise_for_status()

    root = ET.fromstring(resp.text)
    results = []
    for item in root.findall("item"):
        name_el = item.find("name")
        year_el = item.find("yearpublished")
        results.append({
            "rpggeek_id": int(item.get("id")),
            "name": name_el.get("value") if name_el is not None else "",
            "year_published": (
                int(year_el.get("value")) if year_el is not None else None
            ),
        })
    return results


async def get_rpg_details(rpggeek_id: int) -> dict | None:
    """Fetch details for a single rpgitem."""
    async with httpx.AsyncClient(timeout=15, headers=_bgg_headers()) as client:
        resp = await client.get(
            THING_URL, params={"id": rpggeek_id, "type": "rpgitem"}
        )
        resp.raise_for_status()

    root = ET.fromstring(resp.text)
    item = root.find("item")
    if item is None:
        return None

    name_el = item.find("name[@type='primary']")
    alternate_el = item.find("name[@type='alternate']")
    year_el = item.find("yearpublished")
    image_el = item.find("image")
    desc_el = item.find("description")

    # Extract language from language links
    language = None
    for link in item.findall("link[@type='language']"):
        language = link.get("value", "").lower()
        break

    # Extract genre from rpggenre links
    genre = None
    for link in item.findall("link[@type='rpggenre']"):
        genre = link.get("value")
        break

    return {
        "rpggeek_id": int(item.get("id")),
        "name": name_el.get("value") if name_el is not None else "",
        "original_name": alternate_el.get("value") if alternate_el is not None else None,
        "description": desc_el.text.strip() if desc_el is not None and desc_el.text else None,
        "language": language,
        "genre": genre,
        "year_published": (
            int(year_el.get("value")) if year_el is not None else None
        ),
        "image_url": image_el.text.strip() if image_el is not None and image_el.text else None,
    }
