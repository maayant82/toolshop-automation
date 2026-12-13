# Toolshop Automation

UI test automation for the demo shop [practicesoftwaretesting.com](https://practicesoftwaretesting.com/),
built with **Python**, **Playwright** and **pytest**, using the **Page Object Model** pattern.

## Project structure

```
toolshop-automation/
├── pages/                  # Page objects: locators + actions per page
│   ├── base_page.py        # Shared helpers (open a page, find by data-test)
│   ├── register_page.py    # Registration form, incl. address auto-fill
│   ├── login_page.py       # Login form
│   └── account_page.py     # "My account" area and user menu (logout)
├── tests/
│   ├── test_register.py    # Registration scenarios (1-11)
│   └── test_sign_in.py     # Sign-in scenarios (12-18)
├── conftest.py             # Shared fixtures and test data
├── pytest.ini              # pytest settings (base URL, browser, artifacts)
└── requirements.txt
```

## Setup

Requires Python 3.9+ (the manual CI workflow uses Python 3.12).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## Running the tests

```bash
pytest                      # all tests, headless
pytest -v                   # show every test name
pytest --headed             # watch the browser
pytest -m register          # only registration tests
pytest -m signin            # only sign-in tests
pytest -k password          # tests whose name contains "password"
```

On failure, a screenshot and a Playwright trace are saved to `test-results/`.
In a manual GitHub Actions run, the same files are uploaded as the `test-results`
artifact of a failed run: open the run in the **Actions** tab and download it from the bottom
of the page.

Open a trace with:

```bash
playwright show-trace test-results/<test-folder>/trace.zip
```

## Continuous Integration

The tests are meant to be run **locally** (see [Running the tests](#running-the-tests)).

A GitHub Actions workflow exists in `.github/workflows/tests.yml`, but it runs
**manually only** (**Actions** tab -> **Tests** -> **Run workflow**), not on push or
pull request. The reason: practicesoftwaretesting.com uses **Cloudflare bot protection**,
which blocks requests from GitHub-hosted runners. Instead of the site, the browser gets a
"Performing security verification / Verify you are human" page (HTTP 403,
`cf-mitigated: challenge`), so every test times out waiting for the page to load.
Runs from a home connection are not blocked.

If a test fails in a manual run, traces and screenshots are saved as a downloadable
artifact for 14 days.

## Test data

- **Unique emails:** every registration uses a new random email
  (`qa_<random>@example.com`), so tests pass on repeated runs.
- **Sign-in user:** the site's shared demo users (e.g. `customer@practicesoftwaretesting.com`)
  are often locked by other people's failed login attempts. To stay independent,
  the `registered_user` fixture registers a fresh user through the UI once per test run,
  and all sign-in tests use it.

## Scenarios

| #  | Area     | Scenario |
|----|----------|----------|
| 1  | Register | Successful registration with valid data |
| 2  | Register | Login with the user that was just registered |
| 3  | Register | Each of the 12 required fields missing (parametrized) |
| 4  | Register | Invalid email format |
| 5  | Register | Email that already exists |
| 6  | Register | Password rules: too short, no uppercase, no lowercase, no number, no special char. Two tests: the form is rejected (passes), and the rule-specific message is shown (`xfail`, see KI-1) |
| 7  | Register | Date of birth in the future (checks current behavior, see KI-2) |
| 8  | Register | Date of birth that does not exist (2025-02-30) |
| 9  | Register | Postcode + house number auto-fill street, city and state |
| 10 | Register | Changing the postcode updates the address |
| 11 | Register | Phone with letters is rejected |
| 12 | Sign in  | Successful login |
| 13 | Sign in  | Wrong password |
| 14 | Sign in  | Email that does not exist |
| 15 | Sign in  | Empty email / password / both (parametrized) |
| 16 | Sign in  | Page refresh keeps the user logged in |
| 17 | Sign in  | After logout the personal area is not accessible |
| 18 | Sign in  | Personal area without login redirects to login |

## Known Issues

Tests that cover a known issue are marked `xfail(strict=True)`. They are reported
as `XFAIL` while the bug exists. When the bug is fixed they turn into a failure
(`XPASS(strict)`), as a reminder to remove the `xfail` mark.

### KI-1: Password errors do not match the password rules

**Severity:** Medium. Registration is blocked correctly, but the user is not told
which rule failed and is given wrong information (minimum 6 instead of 8, "invalid
characters" when no invalid character was used).

**Steps to reproduce:**
1. Open https://practicesoftwaretesting.com/auth/register
2. Fill all fields with valid data.
3. Enter one of the passwords from the table below and click **Register**.

The hint under the field says the password must: be at least 8 characters long,
contain both uppercase and lowercase letters, include at least one number, and
have at least one special symbol.

| Password    | Rule broken        | Expected result | Actual result |
|-------------|--------------------|-----------------|---------------|
| `Abcd1!x`   | Shorter than 8     | "The password field must be at least 8 characters." | "Password must be minimal 6 characters long." |
| `abcdef1!x` | No uppercase       | "The password field must contain at least one uppercase and one lowercase letter." | "Password can not include invalid characters." |
| `ABCDEF1!X` | No lowercase       | "The password field must contain at least one uppercase and one lowercase letter." | "Password can not include invalid characters." |
| `Abcdefgh!` | No number          | "The password field must contain at least one number." | "Password can not include invalid characters." |
| `Abcdefgh1` | No special symbol  | "The password field must contain at least one symbol." | "Password can not include invalid characters." |

The expected texts are what the site's own API returns for these passwords
(`POST https://api.practicesoftwaretesting.com/users/register`). The page blocks the
form before it reaches the API, so the user never sees them.

**Tests:** `test_register_weak_password_error_message` (xfail).

### KI-2: Future date of birth gives a misleading error

**Severity:** Low. The registration is blocked correctly, but the message
does not explain the real problem.

**Steps to reproduce:**
1. Open https://practicesoftwaretesting.com/auth/register
2. Fill all fields with valid data.
3. Enter a date of birth in the future (for example, January 1st of next year) and click **Register**.

**Expected result:** An error on the Date of Birth field saying the date cannot be
in the future.

**Actual result:** No error on the Date of Birth field. The form is sent to the
server, which rejects it, and a general error appears above the form:
"Customer must be 18 years old."

**Tests:** `test_register_future_date_of_birth` checks the current behavior
(general error with this text, no field error, the user stays on the register page),
so any change in this behavior will be noticed.

Created by Maayan
