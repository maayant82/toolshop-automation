from playwright.sync_api import Page

from pages.base_page import BasePage


class AccountPage(BasePage):
    """The personal area ("My account") plus the user menu in the header."""

    path = "/account"

    def __init__(self, page: Page):
        super().__init__(page)
        self.page_title = self.by_test_id("page-title")
        self.user_menu = self.by_test_id("nav-menu")
        self.sign_out_link = self.by_test_id("nav-sign-out")
        self.sign_in_link = self.by_test_id("nav-sign-in")

    def logout(self) -> None:
        self.user_menu.click()
        self.sign_out_link.click()
