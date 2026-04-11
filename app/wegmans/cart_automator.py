import logging
import os
import random
import urllib.parse
from typing import List, Optional

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from app.wegmans.models import CartResult

logger = logging.getLogger(__name__)

WEGMANS_BASE = "https://www.wegmans.com"
HEADLESS = os.environ.get("HEADLESS", "true").lower() != "false"


class WegmansCartAutomator:
    """
    Uses Playwright (headless Chromium) to log in to wegmans.com, search for
    each grocery item using the site's own search, and add the best match to
    the cart — no external API required.

    At the end of a successful run the Wegmans cart URL is available so the
    caller can open it in the user's browser for final review.
    """

    CART_URL = f"{WEGMANS_BASE}/cart"

    def __init__(
        self,
        username: str,
        password: str,
        store_id: str,
        saved_storage_state: Optional[str] = None,
    ):
        self.username = username
        self.password = password
        self.store_id = store_id
        self.saved_storage_state = saved_storage_state
        # Populated after fill_cart() so the caller can persist session cookies
        self.final_storage_state: Optional[str] = None

    # ─── Public API ───────────────────────────────────────────────────────────

    async def fill_cart(self, items: List[str]) -> List[CartResult]:
        """
        Log in once, then search for each item and add the best match to cart.

        Args:
            items: List of grocery item name strings (e.g. ["whole milk", "eggs"]).

        Returns:
            List of CartResult, one per input item.
        """
        results: List[CartResult] = []

        async with async_playwright() as pw:
            browser: Browser = await pw.chromium.launch(
                headless=HEADLESS,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--disable-blink-features=AutomationControlled",
                ],
            )

            context = await self._make_context(browser)
            page = await context.new_page()

            try:
                # Log in (or validate cached session)
                await self._ensure_logged_in(page)

                # Process each item
                for item in items:
                    result = await self._search_and_add(page, item)
                    results.append(result)
                    logger.info(
                        "%-30s → %s",
                        item,
                        "✓ added" if result.added else f"✗ {result.error}",
                    )

                # Save session cookies for next run (avoids repeated logins)
                import json
                self.final_storage_state = json.dumps(
                    await context.storage_state()
                )

            finally:
                await browser.close()

        return results

    # ─── Browser helpers ──────────────────────────────────────────────────────

    async def _make_context(self, browser: Browser) -> BrowserContext:
        kwargs = dict(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            ),
        )
        if self.saved_storage_state:
            import json
            kwargs["storage_state"] = json.loads(self.saved_storage_state)

        context = await browser.new_context(**kwargs)
        # Mask the webdriver flag to reduce bot-detection risk
        await context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        return context

    async def _ensure_logged_in(self, page: Page) -> None:
        """Log in, or verify the cached session is still valid."""
        await page.goto(WEGMANS_BASE, wait_until="domcontentloaded")
        if await self._is_logged_in(page):
            logger.info("Using cached Wegmans session")
            return
        await self._login(page)

    async def _login(self, page: Page) -> None:
        logger.info("Logging in to wegmans.com")
        await page.goto(f"{WEGMANS_BASE}/signin", wait_until="networkidle")
        await page.fill('input[name="email"]', self.username)
        await self._pause()
        await page.fill('input[name="password"]', self.password)
        await self._pause()
        await page.click('button[type="submit"]')
        await page.wait_for_url(
            lambda url: "/signin" not in url, timeout=20_000
        )
        await page.wait_for_load_state("networkidle")
        logger.info("Login successful")

    async def _is_logged_in(self, page: Page) -> bool:
        try:
            await page.wait_for_selector(
                '[data-testid="account-menu"], [aria-label="My Account"]',
                timeout=3_000,
            )
            return True
        except Exception:
            return False

    # ─── Search + add-to-cart ─────────────────────────────────────────────────

    async def _search_and_add(self, page: Page, query: str) -> CartResult:
        """
        Navigate to the Wegmans search results page for `query`, then click
        the "Add to Cart" button on the first matching product.
        """
        search_url = (
            f"{WEGMANS_BASE}/search/?query={urllib.parse.quote(query)}"
            f"&store={self.store_id}"
        )

        try:
            await page.goto(search_url, wait_until="networkidle", timeout=20_000)

            # Try to grab the first product tile's name before clicking
            product_name = await self._get_first_product_name(page)

            # Find and click the first "Add to Cart" button on the page
            add_btn = page.locator(
                '[data-testid="add-to-cart-button"], '
                'button:has-text("Add to Cart"), '
                'button:has-text("Add")'
            ).first

            await add_btn.wait_for(state="visible", timeout=10_000)
            await add_btn.click()
            await self._pause(600, 1400)

            return CartResult(
                item_query=query,
                product_name=product_name,
                added=True,
                error=None,
            )

        except Exception as exc:
            logger.warning("Failed to add %r to cart: %s", query, exc)
            return CartResult(
                item_query=query,
                product_name=None,
                added=False,
                error=str(exc),
            )

    async def _get_first_product_name(self, page: Page) -> Optional[str]:
        """Try to extract the first product name from the search results."""
        selectors = [
            '[data-testid="product-name"]',
            '.product-name',
            'h2.name',
            '[class*="ProductName"]',
        ]
        for selector in selectors:
            try:
                el = page.locator(selector).first
                await el.wait_for(timeout=3_000)
                text = await el.text_content()
                if text:
                    return text.strip()
            except Exception:
                continue
        return None

    @staticmethod
    async def _pause(min_ms: int = 300, max_ms: int = 800) -> None:
        """Small random delay to reduce bot-detection risk."""
        import asyncio
        await asyncio.sleep(random.randint(min_ms, max_ms) / 1000)
