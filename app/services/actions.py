from playwright.async_api import async_playwright
import asyncio

class ActionService:
    def __init__(self):
        self.browser = None
        self.context = None
        self.page = None

    async def ensure_browser(self):
        if not self.browser:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(headless=False)
            self.context = await self.browser.new_context()
            self.page = await self.context.new_page()

    async def open_url(self, url):
        await self.ensure_browser()
        await self.page.goto(url)
        return f"Opened {url}"

    async def search_google(self, query):
        await self.ensure_browser()
        await self.page.goto(f"https://www.google.com/search?q={query}")
        return f"Searched for {query}"

    async def perform_task(self, command):
        # Very basic intent parsing for now
        cmd = command.lower()
        if "whatsapp" in cmd:
            await self.open_url("https://web.whatsapp.com")
            return "Opening WhatsApp for you."
        elif "youtube" in cmd:
            await self.open_url("https://www.youtube.com")
            return "Opening YouTube."
        elif "google" in cmd:
            await self.search_google(cmd.replace("google", "").strip())
            return "Searching Google."
        return "I'm not sure how to perform that task yet."

action_service = ActionService()
