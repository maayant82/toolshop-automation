import time
from typing import Dict

from playwright.sync_api import Locator, Page, Request

from pages.base_page import BasePage

# Logical field name -> value of the data-test attribute on the input.
FIELD_TEST_IDS: Dict[str, str] = {
    "first_name": "first-name",
    "last_name": "last-name",
    "dob": "dob",
    "country": "country",
    "postal_code": "postal_code",
    "house_number": "house_number",
    "street": "street",
    "city": "city",
    "state": "state",
    "phone": "phone",
    "email": "email",
    "password": "password",
}

POSTCODE_LOOKUP_PATH = "/postcode-lookup"
# How long the lookup traffic must be quiet before we trust the address fields.
LOOKUP_QUIET_SECONDS = 0.5
LOOKUP_TIMEOUT_SECONDS = 10


class RegisterPage(BasePage):
    path = "/auth/register"

    def __init__(self, page: Page):
        super().__init__(page)
        self.form = self.by_test_id("register-form")
        self.submit_button = self.by_test_id("register-submit")
        self.form_error = self.by_test_id("register-error")

        # The site sends the address lookup request more than once for a single
        # change. We count open lookup requests so we can wait for all of them.
        self._open_lookups = 0
        self._last_lookup_activity = 0.0
        page.on("request", self._on_request_started)
        page.on("requestfinished", self._on_request_done)
        page.on("requestfailed", self._on_request_done)

    # ---------- address lookup tracking ----------

    @staticmethod
    def _is_lookup(request: Request) -> bool:
        return POSTCODE_LOOKUP_PATH in request.url and request.method == "GET"

    def _on_request_started(self, request: Request) -> None:
        if self._is_lookup(request):
            self._open_lookups += 1
            self._last_lookup_activity = time.monotonic()

    def _on_request_done(self, request: Request) -> None:
        if self._is_lookup(request):
            self._open_lookups -= 1
            self._last_lookup_activity = time.monotonic()

    def wait_for_address_lookup_to_settle(self) -> None:
        """Wait until no lookup request is open and none started recently."""
        deadline = time.monotonic() + LOOKUP_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            quiet_for = time.monotonic() - self._last_lookup_activity
            if self._open_lookups == 0 and quiet_for >= LOOKUP_QUIET_SECONDS:
                return
            # Short wait that also lets Playwright process network events.
            self.page.wait_for_timeout(100)
        raise TimeoutError("Address lookup requests did not finish in time")

    def open(self) -> None:
        super().open()
        self.form.wait_for()

    # ---------- locators ----------

    def field(self, name: str) -> Locator:
        return self.by_test_id(FIELD_TEST_IDS[name])

    def field_error(self, name: str) -> Locator:
        return self.by_test_id(f"{FIELD_TEST_IDS[name]}-error")

    # ---------- actions ----------

    def select_country(self, country_code: str) -> None:
        self.field("country").select_option(country_code)

    def fill_postcode_and_house_number(self, postal_code: str, house_number: str) -> dict:
        """Fill the two address fields that trigger the address lookup.

        Returns the JSON body the lookup API sent back, so tests can compare
        it with what the form shows.
        """
        self.field("postal_code").fill(postal_code)
        with self._expect_lookup(postal_code, house_number) as response_info:
            self.field("house_number").fill(house_number)
        self.wait_for_address_lookup_to_settle()
        return response_info.value.json()

    def change_postcode(self, postal_code: str) -> dict:
        """Change only the postcode and return the new lookup result."""
        house_number = self.field("house_number").input_value()
        with self._expect_lookup(postal_code, house_number) as response_info:
            self.field("postal_code").fill(postal_code)
        self.wait_for_address_lookup_to_settle()
        return response_info.value.json()

    def _expect_lookup(self, postal_code: str, house_number: str):
        """Wait for the lookup response that belongs to these exact values."""
        return self.page.expect_response(
            lambda r: self._is_lookup(r.request)
            and f"postcode={postal_code}" in r.url
            and f"house_number={house_number}" in r.url
        )

    def fill_form(self, data: Dict[str, str]) -> None:
        """Fill every field that appears in `data`.

        Address fields are filled in a fixed order: country, postcode and
        house number first, so the address auto-fill has finished before we
        type our own street, city and state. Fields missing from `data`
        are left untouched.
        """
        for name in ("first_name", "last_name", "dob"):
            if name in data:
                self.field(name).fill(data[name])

        if "country" in data:
            self.select_country(data["country"])

        if {"country", "postal_code", "house_number"} <= data.keys():
            self.fill_postcode_and_house_number(data["postal_code"], data["house_number"])
        else:
            for name in ("postal_code", "house_number"):
                if name in data:
                    self.field(name).fill(data[name])

        for name in ("street", "city", "state", "phone", "email", "password"):
            if name in data:
                self.field(name).fill(data[name])

    def clear_field(self, name: str) -> None:
        self.field(name).fill("")

    def submit(self) -> None:
        self.submit_button.click()

    def register(self, data: Dict[str, str]) -> None:
        self.open()
        self.fill_form(data)
        self.submit()
