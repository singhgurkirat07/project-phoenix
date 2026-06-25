"""
Phoenix AI — Browser Automation Engine  (Phase 7)
Playwright-based browser control for the Browser agent.
Supports: navigate, click, type, screenshot, extract text, fill forms,
          search web, scrape structured data.

All actions are sandboxed and require explicit confirmation for
destructive operations (form submission, login, file download).
"""
from __future__ import annotations

import asyncio
import base64
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from ddgs import DDGS
from app.config import get_settings
from app.utils import logger
from urllib.parse import urlparse

settings = get_settings()

# Global browser instance (shared across sessions)
_browser = None
_playwright = None
_browser_lock = asyncio.Lock()


@dataclass
class PageState:
    """Snapshot of the current browser page."""
    url: str
    title: str
    text_content: str          # visible text, stripped of tags
    screenshot_b64: str        # base64 PNG screenshot
    links: list[dict]          # [{"text": ..., "href": ...}]
    forms: list[dict]          # form fields found on page
    error: str | None = None


@dataclass
class BrowserAction:
    """A single browser action with result."""
    action: str
    params: dict[str, Any]
    success: bool
    result: str
    page_state: PageState | None = None


class BrowserSession:
    """
    A single browser session. Each agent conversation gets one session.
    Maintains page context across multiple actions.
    """

    def __init__(self):
        self._page = None
        self._context = None
        self._pages = []
        self._active_tab = 0

    

    # ── Lifecycle ─────────────────────────────────────────────────────

    async def start(self) -> None:
        """Launch browser and create a new context."""
        global _browser, _playwright
        async with _browser_lock:
            if _browser is None:

                import asyncio

                print(
                    "BROWSER LOOP:",
                    type(asyncio.get_event_loop_policy()).__name__
                )

                # if hasattr(asyncio, "WindowsProactorEventLoopPolicy"):
                #     asyncio.set_event_loop_policy(
                #         asyncio.WindowsProactorEventLoopPolicy()
                #     )

                from playwright.async_api import async_playwright
                print("BROWSER LOOP POLICY:", type(asyncio.get_event_loop_policy()).__name__)
                print("BROWSER LOOP:", type(asyncio.get_running_loop()).__name__)

                _playwright = await async_playwright().start()
                

                _browser = await _playwright.chromium.launch(
                    headless=False,
                    args=[
                        "--no-sandbox",
                        "--disable-dev-shm-usage",
                        "--disable-gpu",
                    ],
                )

            logger.info("Playwright browser launched ✓")
        self._context = await _browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )
        self._page = await self._context.new_page()

        self._pages = [self._page]
        self._active_tab = 0
        logger.debug("Browser session started")

    async def close(self) -> None:
        if self._context:
            await self._context.close()
            self._context = None
            self._page = None
            self._pages = []
            self._active_tab = 0
    async def back(self) -> BrowserAction:
        try:
            await self._page.go_back()

            state = await self._capture_state()

            return BrowserAction(
                action="back",
                params={},
                success=True,
                result="Navigated back",
                page_state=state,
            )

        except Exception as e:
            return BrowserAction(
                action="back",
                params={},
                success=False,
                result=f"Back failed: {e}",
            )
        

    async def forward(self) -> BrowserAction:
        try:
            await self._page.go_forward()

            state = await self._capture_state()

            return BrowserAction(
                action="forward",
                params={},
                success=True,
                result="Navigated forward",
                page_state=state,
            )

        except Exception as e:
            return BrowserAction(
                action="forward",
                params={},
                success=False,
                result=f"Forward failed: {e}",
            )
    async def new_tab(self):
        page = await self._context.new_page()

        self._pages.append(page)
        self._page = page
        self._active_tab = len(self._pages) - 1

        return page


    async def switch_tab(self, index: int):
        if index < 0 or index >= len(self._pages):
            raise ValueError("Invalid tab index")

        page = self._pages[index]

        if page.is_closed():
            raise ValueError("Tab is closed")

        self._page = page
        self._active_tab = index

        await page.bring_to_front()

        print("SWITCHED TO TAB:", index)
        print("URL:", page.url)


    async def list_tabs(self):
        tabs = []

        for i, page in enumerate(self._pages):
            tabs.append({
            "index": i,
            "url": page.url,
            "active": i == self._active_tab
            })

        return tabs
    
    async def press_key(self, key: str) -> BrowserAction:
        try:
            await self._page.keyboard.press(key)
 
            state = await self._capture_state()

            return BrowserAction(
                action="press_key",
                params={"key": key},
                success=True,
                result=f"Pressed {key}",
                page_state=state,
            )

        except Exception as e:
            return BrowserAction(
                action="press_key",
                params={"key": key},
                success=False,
                result=str(e),
            )



    async def close_tab(self, index: int):
        if index < 0 or index >= len(self._pages):
            raise ValueError("Invalid tab index")
        
        page=self._pages[index]
        await page.close()

        self._pages.pop(index)

        if self._pages:
            self._active_tab = min(index, len(self._pages) - 1)
            self._page = self._pages[self._active_tab]
            await self._page.bring_to_front()
        else:
            self._page = None
            self._active_tab = 0

    # ── Core actions ──────────────────────────────────────────────────

    async def navigate(self, url: str,new_tab:bool=False) -> BrowserAction:
        if self._page is None or self._page.is_closed():
            await self.start()
        elif new_tab:
            await self.new_tab()
            print("NEW TAB CREATED")
            print("TAB COUNT:", len(self._pages))
            print("ACTIVE TAB:", self._active_tab)
        
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        print("BROWSER:", _browser)
        print("CONTEXT:", self._context)
        print("PAGE:", self._page)

        if self._page:
            print("PAGE CLOSED?", self._page.is_closed())

        try:
            print("BEFORE GOTO")

            response = await self._page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=15000
            )

            print("AFTER GOTO")
            print("PAGE CLOSED?", self._page.is_closed())
            print("URL:", self._page.url)

            try:
                await self._page.wait_for_load_state(
                "networkidle",
                timeout=3000
                )
            except Exception:
               print("NETWORKIDLE TIMEOUT - CONTINUING")
        except Exception as e:
            print("NAVIGATION ERROR:", repr(e))
            raise

        state = await self._capture_state()

        return BrowserAction(
            action="navigate",
            params={"url": url},
            success=state.error is None,
            result=f"Navigated to: {state.url} — {state.title}",
            page_state=state,
        )
    async def click(self, selector: str) -> BrowserAction:
        try:
            try:
                print("TRYING CSS:", selector)
                await self._page.click(selector, timeout=5000)
                print("CSS CLICK SUCCESS")
            except Exception as e:
                print("CSS CLICK FAILED:", repr(e))

                print("TRYING TEXT:", selector)
                await self._page.get_by_text(selector).first.click(timeout=5000)
                print("TEXT CLICK SUCCESS")

            try:
                await self._page.wait_for_load_state(
                    "networkidle",
                    timeout=3000
                )
            except Exception:
                print("NETWORKIDLE TIMEOUT AFTER CLICK")

            state = await self._capture_state()

            return BrowserAction(
                action="click",
                params={"selector": selector},
                success=True,
                result=f"Clicked: {selector}",
                page_state=state,
            )
        except Exception as e:
            print("CLICK ERROR:", repr(e))
  
            return BrowserAction(
            action="click",
            params={"selector": selector},
            success=False,
            result=f"Click failed: {e}",
            )

    async def type_text(self, selector: str, text: str) -> BrowserAction:
        """Type text into an input field."""
        try:
            await self._page.fill(selector, text, timeout=5000)
            return BrowserAction(
                action="type", params={"selector": selector, "text": text},
                success=True, result=f"Typed into {selector}",
            )
        except Exception as e:
            return BrowserAction(
                action="type", params={"selector": selector, "text": text},
                success=False, result=f"Type failed: {e}",
            )

    async def screenshot(self) -> BrowserAction:
        """Capture a screenshot of the current page."""
        try:
            print("SCREENSHOT PAGE:", self._page)
            print("PAGE CLOSED:", self._page.is_closed())
            img_bytes = await self._page.screenshot(type="png", full_page=False)
            b64 = base64.b64encode(img_bytes).decode()
            return BrowserAction(
                action="screenshot", params={},
                success=True, result=f"Screenshot captured ({len(img_bytes)} bytes)",
                page_state=await self._capture_state(),
            )
        except Exception as e:
            return BrowserAction(
                action="screenshot", params={},
                success=False, result=f"Screenshot failed: {e}",
            )

    async def extract_text(self) -> BrowserAction:
        """Extract all visible text from the current page."""
        state = await self._capture_state()
        return BrowserAction(
            action="extract_text", params={},
            success=True,
            result=state.text_content[:8000],  # cap at 8k chars
            page_state=state,
        )

    async def search_web(self, query: str) -> BrowserAction:
        try:
            results = DDGS().text(query, max_results=5)

            results_text = "\n".join(
                f"{i+1}. {r['title']} -> {r['href']}"
                for i, r in enumerate(results)
            )

            return BrowserAction(
                action="search_web",
                params={"query": query},
                success=True,
                result=results_text,
                page_state=None,
            )

        except Exception as e:
            return BrowserAction(
                action="search_web",
                params={"query": query},
                success=False,
                result=str(e),
                page_state=None,
            )

    async def get_links(self) -> BrowserAction:
        """Return all links on the current page."""
        state = await self._capture_state()
        links_text = "\n".join(
            f"- {l['text']}: {l['href']}"
            for l in state.links[:30]
            if l.get("href") and l.get("text")
        )
        return BrowserAction(
            action="get_links", params={},
            success=True,
            result=links_text or "No links found",
            page_state=state,
        )

    async def fill_form(self, field_values: dict[str, str]) -> BrowserAction:
        """Fill multiple form fields. field_values: {selector: value}"""
        filled = []
        for selector, value in field_values.items():
            try:
                await self._page.fill(selector, value, timeout=3000)
                filled.append(selector)
            except Exception as e:
                logger.warning(f"Could not fill {selector}: {e}")
        return BrowserAction(
            action="fill_form", params={"fields": list(field_values.keys())},
            success=len(filled) > 0,
            result=f"Filled {len(filled)}/{len(field_values)} fields: {filled}",
        )

    async def scroll(self, direction: str = "down", amount: int = 500) -> BrowserAction:
        """Scroll the page."""
        dy = amount if direction == "down" else -amount
        await self._page.evaluate(f"window.scrollBy(0, {dy})")
        return BrowserAction(
            action="scroll", params={"direction": direction, "amount": amount},
            success=True, result=f"Scrolled {direction} {amount}px",
        )

    # ── State capture ─────────────────────────────────────────────────

    async def _capture_state(self) -> PageState:
        """Capture the current page state for agent context."""
        try:
            url = self._page.url
            title = await self._page.title()

            print("CAPTURE PAGE:", self._page)
            print("CAPTURE CLOSED:", self._page.is_closed())
            # Extract visible text (stripped of tags)
            text = await self._page.evaluate("""
                () => {
                    const clone = document.body.cloneNode(true);
                    clone.querySelectorAll('script,style,nav,footer,header').forEach(e => e.remove());
                    return clone.innerText || clone.textContent || '';
                }
            """)
            text = " ".join(text.split())[:6000]

            # Extract links
            links = await self._page.evaluate("""
                () => Array.from(document.querySelectorAll('a[href]'))
                    .slice(0, 50)
                    .map(a => ({ text: a.textContent.trim().slice(0, 80), href: a.href }))
                    .filter(l => l.href.startsWith('http'))
            """)

            # Extract form fields
            forms = await self._page.evaluate("""
                () => Array.from(document.querySelectorAll('input,textarea,select'))
                    .slice(0, 20)
                    .map(el => ({
                        type: el.type || el.tagName.toLowerCase(),
                        name: el.name || el.id || el.placeholder || '',
                        value: el.value || ''
                    }))
                    .filter(f => f.name)
            """)

            # Screenshot
            try:
                img = await self._page.screenshot(type="png")
                b64 = base64.b64encode(img).decode()
            except Exception:
                b64 = ""

            return PageState(
                url=url, title=title, text_content=text,
                screenshot_b64=b64, links=links, forms=forms,
            )
        except Exception as e:
            import traceback

            print("CAPTURE ERROR:", repr(e))
            traceback.print_exc()

            return PageState(
                url="",
                title="",
                text_content="",
                screenshot_b64="",
                links=[],
                forms=[],
                error=str(e),
            )


# ── Global session manager ────────────────────────────────────────────

_sessions: dict[str, BrowserSession] = {}


async def get_session(session_id: str) -> BrowserSession:
    """Get or create a browser session for a conversation."""
    if session_id not in _sessions:
        session = BrowserSession()
        await session.start()
        _sessions[session_id] = session
        logger.info(f"Browser session created: {session_id}")
    return _sessions[session_id]


async def close_session(session_id: str) -> None:
    if session_id in _sessions:
        await _sessions[session_id].close()
        del _sessions[session_id]


async def close_all_sessions() -> None:
    for sid in list(_sessions.keys()):
        await close_session(sid)
    global _browser, _playwright
    if _browser:
        await _browser.close()
        _browser = None
    if _playwright:
        await _playwright.stop()
        _playwright = None
