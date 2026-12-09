import uuid
from typing import Dict

import pytest
from playwright.sync_api import Browser, Page, expect

from pages.account_page import AccountPage
from pages.login_page import LoginPage
from pages.register_page import RegisterPage

VALID_PASSWORD = "Str0ng!Pass#2026"

# The demo site is shared by many testers and is sometimes slow,
# so give assertions a bit more time than the 5 second default.
expect.set_options(timeout=10_000)


def make_unique_email() -> str:
    """A new email on every call, so registration works on repeated runs."""
    return f"qa_{uuid.uuid4().hex[:12]}@example.com"


def make_valid_user() -> Dict[str, str]:
    """Registration data where every field is valid."""
    return {
        "first_name": "Test",
        "last_name": "Automation",
        "dob": "1990-05-15",
        "country": "NL",
        "postal_code": "1012JS",
        "house_number": "1",
        "street": "Damstraat",
        "city": "Amsterdam",
        "state": "Noord-Holland",
        "phone": "0612345678",
        "email": make_unique_email(),
        "password": VALID_PASSWORD,
    }


# ---------- test data fixtures ----------

@pytest.fixture
def valid_user() -> Dict[str, str]:
    """Fresh, valid registration data (with a unique email) for one test."""
    return make_valid_user()


@pytest.fixture(scope="session")
def registered_user(browser: Browser, base_url: str) -> Dict[str, str]:
    """One user registered through the UI at the start of the run.

    The site's shared demo users are often locked by other people's failed
    login attempts, so the sign-in tests use their own user instead.
    """
    user = make_valid_user()
    context = browser.new_context(base_url=base_url)
    page = context.new_page()
    RegisterPage(page).register(user)
    # A successful registration sends the user to the login page.
    expect(page).to_have_url(f"{base_url}/auth/login")
    context.close()
    return user


# ---------- page object fixtures ----------

@pytest.fixture
def register_page(page: Page) -> RegisterPage:
    return RegisterPage(page)


@pytest.fixture
def login_page(page: Page) -> LoginPage:
    return LoginPage(page)


@pytest.fixture
def account_page(page: Page) -> AccountPage:
    return AccountPage(page)
