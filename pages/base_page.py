from playwright.sync_api import Locator, Page


class BasePage:
    """Common helpers shared by all page objects."""

    path = "/"

    def __init__(self, page: Page):
        self.page = page

    def open(self) -> None:
        # base_url comes from pytest.ini, so a relative path is enough
        self.page.goto(self.path)

    def by_test_id(self, test_id: str) -> Locator:
        """The site marks elements with a data-test attribute."""
        return self.page.locator(f"[data-test='{test_id}']")
