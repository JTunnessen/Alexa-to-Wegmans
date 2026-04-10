import logging
import os
import random
from typing import List, Optional, Tuple

from playwright.async_api import Browser, Page, async_playwright

from app.wegmans.models import CartResult, SearchResult

logger = logging.getLogger(__name__)

WEGMANS_BASE = "https://www.wegmans.com"
HEADLESS = os.environ.get("HEADLESS", "true").lower() != "false"


class WegmansCartAutomator:
    """
    Uses Playwright (headless Chromium) to log in to wegmans.com and add
    items to the cart. One browser instance is used for the entire job to
    avoid repeated logins.
    """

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
        # JSON string from a previous context.storage_state() call (optional)
        self.saved_storage_state = saved_storage_state
        # Populated after fill_cart() completes for the caller to persist
        self.final_storage_state: Optional[str] = None

    async def fill_cart(
        self,
        search_results: List[Tuple[str, Optional[SearchResult]]],
    ) -> List[CartResult]:
        """
        Log in once, then add each item's best-match product to the cart.

        Args:
            search_results: List of (original_query, SearchResult_or_None) tuples.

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

            context_kwargs = dict(
                viewport={"width": 1280, "height": 800},
                user_agent=(
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
                ),
            )
            if self.saved_storage_state:
                import json
                context_kwargs["storage_state"] = json.loads(self.saved_storage_state)

            context = await browser.new_context(**context_kwargs)

            # Mask navigator.webdriver to reduce bot-detection risk
            await context.add_init_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )

            page = await context.new_page()

            try:
                if not self.saved_storage_state:
                    await self._login(page)
                else:
                    # Verify session is still valid; re-login if not
                    await page.goto(WEGMANS_BASE, wait_until="networkidle")
                    if not await self._is_logged_in(page):
                        logger.info("Cached session expired, re-logging in")
                        await self._login(page)

                for query, result in search_results:
                    cart_result = await self._add_product_to_cart(page, query, result)
                    results.append(cart_result)

                # Persist session cookies for next run
                import json
                state = await context.storage_state()
                self.final_storage_state = json.dumps(state)

            finally:
                await browser.close()

        return results

    async def _login(self, page: Page) -> None:
        logger.info("Logging in to wegmans.com")
        await page.goto(f"{WEGMANS_BASE}/signin", wait_until="networkidle")
        await page.fill('input[name="email"]', self.username)
        await self._human_delay()
        await page.fill('input[name="password"]', self.password)
        await self._human_delay()
        await page.click('button[type="submit"]')
        # Wait for navigation away from sign-in page
        await page.wait_for_url(lambda url: "/signin" not in url, timeout=20_000)
        await page.wait_for_load_state("networkidle")
        logger.info("Login successful")

    async def _is_logged_in(self, page: Page) -> bool:
        try:
            await page.wait_for_selector('[data-testid="account-menu"]', timeout=3_000)
            return True
        except Exception:
            return False

    async def _add_product_to_cart(
        self,
        page: Page,
        original_query: str,
        result: Optional[SearchResult],
    ) -> CartResult:
        if result is None:
            return CartResult(
                item_query=original_query,
                product_name=None,
                added=False,
                error="No search result found via Wegmans API",
            )

        try:
            product_url = (
                f"{WEGMANS_BASE}/store/{self.store_id}/product/{result.product_id}"
            )
            logger.info("Adding %r (%s) to cart", original_query, result.name)
            await page.goto(product_url, wait_until="networkidle", timeout=20_000)

            add_btn = page.locator('[data-testid="add-to-cart-button"]')
            await add_btn.wait_for(timeout=10_000)
            await add_btn.click()
            await self._human_delay(500, 1500)

            return CartResult(
                item_query=original_query,
                product_name=result.name,
                added=True,
                error=None,
            )

        except Exception as exc:
            logger.warning(
                "Failed to add %r to cart: %s", original_query, exc
            )
            return CartResult(
                item_query=original_query,
                product_name=result.name if result else None,
                added=False,
                error=str(exc),
            )

    @staticmethod
    async def _human_delay(min_ms: int = 300, max_ms: int = 900) -> None:
        """Small random pause to reduce bot-detection risk."""
        import asyncio
        await asyncio.sleep(random.randint(min_ms, max_ms) / 1000)
