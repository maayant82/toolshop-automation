import re

import pytest
from playwright.sync_api import Page, expect

from pages.account_page import AccountPage
from pages.login_page import LoginPage

pytestmark = pytest.mark.signin

LOGIN_URL = re.compile(r".*/auth/login$")
ACCOUNT_URL = re.compile(r".*/account$")
INVALID_CREDENTIALS = "Invalid email or password"


def assert_logged_in(page: Page, user) -> None:
    account = AccountPage(page)
    expect(page).to_have_url(ACCOUNT_URL)
    expect(account.page_title).to_have_text("My account")
    expect(account.user_menu).to_contain_text(f"{user['first_name']} {user['last_name']}")


# 12
def test_login_success(login_page: LoginPage, page: Page, registered_user):
    login_page.login(registered_user["email"], registered_user["password"])

    assert_logged_in(page, registered_user)


# 13
def test_login_wrong_password(login_page: LoginPage, page: Page, registered_user):
    login_page.login(registered_user["email"], "WrongPass1!")

    expect(login_page.login_error).to_have_text(INVALID_CREDENTIALS)
    expect(page).to_have_url(LOGIN_URL)


# 14
def test_login_unknown_email(login_page: LoginPage, page: Page):
    login_page.login("no_such_user_9f3c1a@example.com", "Str0ng!Pass#2026")

    expect(login_page.login_error).to_have_text(INVALID_CREDENTIALS)
    expect(page).to_have_url(LOGIN_URL)


# 15
@pytest.mark.parametrize(
    "email_empty, password_empty",
    [
        pytest.param(True, False, id="empty_email"),
        pytest.param(False, True, id="empty_password"),
        pytest.param(True, True, id="both_empty"),
    ],
)
def test_login_empty_fields(login_page: LoginPage, page: Page, registered_user, email_empty, password_empty):
    email = "" if email_empty else registered_user["email"]
    password = "" if password_empty else registered_user["password"]

    login_page.login(email, password)

    if email_empty:
        expect(login_page.email_error).to_have_text("Email is required")
    else:
        expect(login_page.email_error).to_be_hidden()
    if password_empty:
        expect(login_page.password_error).to_have_text("Password is required")
    else:
        expect(login_page.password_error).to_be_hidden()
    expect(page).to_have_url(LOGIN_URL)


# 16
def test_stay_logged_in_after_refresh(login_page: LoginPage, page: Page, registered_user):
    login_page.login(registered_user["email"], registered_user["password"])
    assert_logged_in(page, registered_user)

    page.reload()

    assert_logged_in(page, registered_user)


# 17
def test_logout_blocks_personal_area(login_page: LoginPage, account_page: AccountPage, page: Page, registered_user):
    login_page.login(registered_user["email"], registered_user["password"])
    assert_logged_in(page, registered_user)

    account_page.logout()
    expect(account_page.sign_in_link).to_be_visible()

    account_page.open()
    expect(page).to_have_url(LOGIN_URL)
    expect(account_page.user_menu).to_be_hidden()


# 18
def test_personal_area_without_login_redirects(account_page: AccountPage, page: Page):
    account_page.open()

    expect(page).to_have_url(LOGIN_URL)
    expect(LoginPage(page).form).to_be_visible()
