import re
from datetime import date

import pytest
from playwright.sync_api import Page, expect

from pages.account_page import AccountPage
from pages.login_page import LoginPage
from pages.register_page import RegisterPage

pytestmark = pytest.mark.register

REGISTER_URL = re.compile(r".*/auth/register$")
LOGIN_URL = re.compile(r".*/auth/login$")
ACCOUNT_URL = re.compile(r".*/account$")

REQUIRED_FIELDS = [
    "first_name",
    "last_name",
    "dob",
    "country",
    "postal_code",
    "house_number",
    "street",
    "city",
    "state",
    "phone",
    "email",
    "password",
]


def assert_not_registered(page: Page) -> None:
    """The form was rejected: we are still on the register page."""
    expect(page).to_have_url(REGISTER_URL)


# 1
def test_register_with_valid_data(register_page: RegisterPage, page: Page, valid_user):
    register_page.register(valid_user)

    expect(register_page.form_error).to_be_hidden()
    expect(page).to_have_url(LOGIN_URL)


# 2
def test_login_with_just_registered_user(register_page: RegisterPage, page: Page, valid_user):
    register_page.register(valid_user)
    expect(page).to_have_url(LOGIN_URL)

    LoginPage(page).login(valid_user["email"], valid_user["password"])

    account = AccountPage(page)
    expect(page).to_have_url(ACCOUNT_URL)
    expect(account.page_title).to_have_text("My account")
    expect(account.user_menu).to_contain_text(
        f"{valid_user['first_name']} {valid_user['last_name']}"
    )


# 3 (cases 11-22)
@pytest.mark.parametrize("missing_field", REQUIRED_FIELDS)
def test_register_missing_required_field(
    register_page: RegisterPage, page: Page, valid_user, missing_field
):
    register_page.open()
    if missing_field == "country":
        # A select box cannot be "cleared", so we simply never choose a country.
        data = {k: v for k, v in valid_user.items() if k != "country"}
        register_page.fill_form(data)
    else:
        register_page.fill_form(valid_user)
        register_page.clear_field(missing_field)

    register_page.submit()

    expect(register_page.field_error(missing_field)).to_contain_text("required")
    assert_not_registered(page)


# 4
def test_register_invalid_email_format(register_page: RegisterPage, page: Page, valid_user):
    valid_user["email"] = "not-an-email"
    register_page.register(valid_user)

    expect(register_page.field_error("email")).to_have_text("Email format is invalid")
    assert_not_registered(page)


# 5
def test_register_existing_email(register_page: RegisterPage, page: Page, registered_user, valid_user):
    valid_user["email"] = registered_user["email"]
    register_page.register(valid_user)

    expect(register_page.form_error).to_have_text(
        "A customer with this email address already exists."
    )
    assert_not_registered(page)


# 6 (cases 28-32)
# Each password breaks exactly one of the rules listed under the password field.
WEAK_PASSWORDS = [
    pytest.param("Abcd1!x", id="too_short_7_chars"),
    pytest.param("abcdef1!x", id="no_uppercase"),
    pytest.param("ABCDEF1!X", id="no_lowercase"),
    pytest.param("Abcdefgh!", id="no_number"),
    pytest.param("Abcdefgh1", id="no_special_char"),
]

# Expected messages: the site's own API returns these exact texts for each
# rule (POST /users/register), but the page never shows them.
# See README > Known Issues > KI-1.
UI_SHOWS_WRONG_MESSAGE = (
    "KI-1: the page shows a generic/incorrect password error "
    "instead of the rule-specific message"
)
PASSWORD_ERROR_MESSAGES = [
    pytest.param(
        "Abcd1!x",
        "The password field must be at least 8 characters.",
        id="too_short_7_chars",
        marks=pytest.mark.xfail(
            strict=True,
            reason=UI_SHOWS_WRONG_MESSAGE + ' (shows "Password must be minimal 6 characters long.")',
        ),
    ),
    pytest.param(
        "abcdef1!x",
        "The password field must contain at least one uppercase and one lowercase letter.",
        id="no_uppercase",
        marks=pytest.mark.xfail(
            strict=True,
            reason=UI_SHOWS_WRONG_MESSAGE + ' (shows "Password can not include invalid characters.")',
        ),
    ),
    pytest.param(
        "ABCDEF1!X",
        "The password field must contain at least one uppercase and one lowercase letter.",
        id="no_lowercase",
        marks=pytest.mark.xfail(
            strict=True,
            reason=UI_SHOWS_WRONG_MESSAGE + ' (shows "Password can not include invalid characters.")',
        ),
    ),
    pytest.param(
        "Abcdefgh!",
        "The password field must contain at least one number.",
        id="no_number",
        marks=pytest.mark.xfail(
            strict=True,
            reason=UI_SHOWS_WRONG_MESSAGE + ' (shows "Password can not include invalid characters.")',
        ),
    ),
    pytest.param(
        "Abcdefgh1",
        "The password field must contain at least one symbol.",
        id="no_special_char",
        marks=pytest.mark.xfail(
            strict=True,
            reason=UI_SHOWS_WRONG_MESSAGE + ' (shows "Password can not include invalid characters.")',
        ),
    ),
]


@pytest.mark.parametrize("password", WEAK_PASSWORDS)
def test_register_weak_password_is_rejected(register_page: RegisterPage, page: Page, valid_user, password):
    valid_user["password"] = password
    register_page.register(valid_user)

    expect(register_page.field_error("password")).to_be_visible()
    assert_not_registered(page)


@pytest.mark.parametrize("password, expected_message", PASSWORD_ERROR_MESSAGES)
def test_register_weak_password_error_message(
    register_page: RegisterPage, valid_user, password, expected_message
):
    valid_user["password"] = password
    register_page.register(valid_user)

    password_error = register_page.field_error("password")
    expect(password_error).to_be_visible()
    # The error is already on screen, so a short timeout is enough here.
    expect(password_error).to_have_text(expected_message, timeout=2_000)


# 7
def test_register_future_date_of_birth(register_page: RegisterPage, page: Page, valid_user):
    next_year = date.today().year + 1
    valid_user["dob"] = f"{next_year}-01-01"
    register_page.register(valid_user)

    # Current behavior: no error on the date field itself; the server rejects
    # the form and the page shows a general error above the form.
    # The wording is misleading for a future date (see README > Known Issues > KI-2).
    expect(register_page.form_error).to_have_text("Customer must be 18 years old.")
    expect(register_page.field_error("dob")).to_be_hidden()
    assert_not_registered(page)


# 8
def test_register_non_existing_date_of_birth(register_page: RegisterPage, page: Page, valid_user):
    valid_user["dob"] = "2025-02-30"
    register_page.register(valid_user)

    expect(register_page.field_error("dob")).to_contain_text("valid date")
    assert_not_registered(page)


# 9
def test_address_autofill_from_postcode_and_house_number(register_page: RegisterPage):
    register_page.open()
    register_page.select_country("NL")

    lookup = register_page.fill_postcode_and_house_number("1012JS", "1")

    for name in ("street", "city", "state"):
        assert lookup[name], f"lookup API returned an empty {name}"
        expect(register_page.field(name)).to_have_value(lookup[name])


# 10
def test_address_updates_when_postcode_changes(register_page: RegisterPage):
    register_page.open()
    register_page.select_country("NL")
    first = register_page.fill_postcode_and_house_number("1012JS", "1")
    expect(register_page.field("street")).to_have_value(first["street"])

    second = register_page.change_postcode("3011AA")

    assert second["postcode"] == "3011AA"
    for name in ("street", "city", "state"):
        expect(register_page.field(name)).to_have_value(second[name])
    expect(register_page.field("street")).not_to_have_value(first["street"])


# 11
def test_register_phone_with_letters(register_page: RegisterPage, page: Page, valid_user):
    valid_user["phone"] = "06abc12345"
    register_page.register(valid_user)

    expect(register_page.field_error("phone")).to_have_text("Only numbers are allowed.")
    assert_not_registered(page)
