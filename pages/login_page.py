from playwright.sync_api import Page

from pages.base_page import BasePage


class LoginPage(BasePage):
    path = "/auth/login"

    def __init__(self, page: Page):
        super().__init__(page)
        self.form = self.by_test_id("login-form")
        self.email_input = self.by_test_id("email")
        self.password_input = self.by_test_id("password")
        self.submit_button = self.by_test_id("login-submit")
        self.login_error = self.by_test_id("login-error")
        self.email_error = self.by_test_id("email-error")
        self.password_error = self.by_test_id("password-error")

    def open(self) -> None:
        super().open()
        self.form.wait_for()

    def login(self, email: str, password: str) -> None:
        self.open()
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.submit_button.click()
