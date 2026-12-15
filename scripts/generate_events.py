"""Send fake security events to a running SentinelHub API.

Development tool, not a test: it makes real HTTP requests, so the API and its
databases must be running (``make dependencies-up-silent`` and ``make dev``).
The user must have the analyst or admin role.

Usage (from the project root):

    uv run python -m scripts.generate_events --email analyst@example.com --count 20
    uv run python -m scripts.generate_events --email analyst@example.com --brute-force

The password is read from the SENTINELHUB_PASSWORD environment variable, or
asked for interactively if it is not set.
"""

import argparse
import getpass
import os
import random
import re
import sys
from http import HTTPStatus
from typing import Any

import httpx
from faker import Faker
from faker.providers import BaseProvider

from app.modules.events.domain.enums import EventType
from app.modules.shared.domain.enums import Role

DEFAULT_BASE_URL = "http://localhost:8000"
HEALTH_PATH = "/health/"
LOGIN_PATH = "/api/v1/authentication/login/"
EVENTS_PATH = "/api/v1/event/"
PASSWORD_ENV_VAR = "SENTINELHUB_PASSWORD"

# Same rules as CreateRequest.user
USERNAME_MIN_LENGTH = 3
USERNAME_MAX_LENGTH = 100
USERNAME_INVALID_CHARS = re.compile(r"[^a-zA-Z0-9_]")

# Failed logins sent by --brute-force: more than 5 for the Phase 2 rule
BRUTE_FORCE_ATTEMPTS = 6


# FAKER PROVIDER
class SecurityEventProvider(BaseProvider):
    def event_username(self) -> str:
        username = USERNAME_INVALID_CHARS.sub("_", self.generator.user_name())
        username = username.ljust(USERNAME_MIN_LENGTH, "_")
        return username[:USERNAME_MAX_LENGTH]

    def event_details(self, event_type: EventType) -> dict[str, Any]:
        generators = {
            EventType.LOGIN_FAILED: self._login_failed,
            EventType.LOGIN_SUCCESS: self._login_success,
            EventType.PERMISSION_CHANGED: self._permission_changed,
            EventType.FILE_ACCESS: self._file_access,
            EventType.PASSWORD_RESET: self._password_reset,
        }
        return generators[event_type]()

    def _login_failed(self) -> dict[str, Any]:
        return {
            "reason": self.random_element(
                ["invalid_password", "unknown_user", "account_locked"]
            ),
            "attempt": self.random_int(1, 10),
            "browser": self.random_element(["Firefox", "Chrome", "Safari", "Edge"]),
            "mfa_enabled": self.generator.boolean(),
        }

    def _login_success(self) -> dict[str, Any]:
        return {
            "authentication_method": self.random_element(
                ["password", "oauth", "api_key"]
            ),
            "mfa_used": self.generator.boolean(),
            "device": self.random_element(["Linux", "Windows", "macOS", "Android"]),
            "session_id": self.generator.uuid4(),
        }

    def _permission_changed(self) -> dict[str, Any]:
        previous_role, new_role = random.sample([role.value for role in Role], k=2)
        return {
            "target_user": self.event_username(),
            "previous_role": previous_role,
            "new_role": new_role,
            "changed_by": self.event_username(),
        }

    def _file_access(self) -> dict[str, Any]:
        return {
            "file_name": self.generator.file_name(),
            "action": self.random_element(["read", "write", "download", "delete"]),
            "classification": self.random_element(
                ["public", "internal", "confidential"]
            ),
            "access_granted": self.generator.boolean(),
        }

    def _password_reset(self) -> dict[str, Any]:
        return {
            "reset_method": self.random_element(
                ["email", "admin", "security_question"]
            ),
            "requested_by": self.event_username(),
            "reset_completed": self.generator.boolean(),
        }


def _create_faker() -> Faker:
    fake = Faker()
    fake.add_provider(SecurityEventProvider)
    return fake


# PAYLOADS
def _fake_payload(
    fake: Faker, event_type: EventType | None = None, user: str | None = None
) -> dict[str, Any]:
    event_type = event_type or random.choice(list(EventType))
    return {
        "type": event_type.value,
        "user": user or fake.event_username(),
        "source_ip": fake.ipv4_public() if fake.boolean() else fake.ipv6(),
        "country": fake.country_code(representation="alpha-2"),
        "details": fake.event_details(event_type),
    }


def _random_payloads(fake: Faker, count: int) -> list[dict[str, Any]]:
    return [_fake_payload(fake) for _ in range(count)]


def _brute_force_payloads(fake: Faker) -> list[dict[str, Any]]:
    user = fake.event_username()
    return [
        _fake_payload(fake, event_type=EventType.LOGIN_FAILED, user=user)
        for _ in range(BRUTE_FORCE_ATTEMPTS)
    ]


# API
def _error_message(response: httpx.Response) -> str:
    try:
        body: dict[str, Any] = response.json()
        return str(body["details"]["message"])
    except (ValueError, KeyError, TypeError):
        return response.text


def _keep_cookies_for_host(client: httpx.Client) -> None:
    # The API sets its cookies with Domain=localhost. Browsers accept that, but
    # Python's cookie jar stores it as ".localhost", which does not match the
    # host "localhost", so the cookies would never be sent back. Store them
    # again without a domain so they go with every request of this client.
    cookies = httpx.Cookies()
    for cookie in client.cookies.jar:
        if cookie.value is not None:
            cookies.set(cookie.name, cookie.value, path=cookie.path)
    client.cookies = cookies


def _check_health(client: httpx.Client) -> None:
    try:
        response = client.get(HEALTH_PATH)
    except httpx.RequestError as e:
        sys.exit(f"API unavailable at {client.base_url} ({e}). Is `make dev` running?")

    if response.status_code != HTTPStatus.OK:
        sys.exit(
            f"API is not healthy: {response.status_code} {_error_message(response)}"
        )
    _keep_cookies_for_host(client)  # device cookie


def _login(client: httpx.Client, email: str, password: str) -> None:
    # OAuth2 form, not JSON. The tokens come back as cookies.
    response = client.post(
        LOGIN_PATH,
        data={"username": email, "password": password, "grant_type": "password"},
    )
    if response.status_code != HTTPStatus.OK:
        sys.exit(f"Login failed: {response.status_code} {_error_message(response)}")
    _keep_cookies_for_host(client)  # access and refresh token cookies


def _send_events(client: httpx.Client, payloads: list[dict[str, Any]]) -> int:
    failed = 0
    for number, payload in enumerate(payloads, start=1):
        prefix = f"[{number}/{len(payloads)}]"
        try:
            response = client.post(EVENTS_PATH, json=payload)
        except httpx.RequestError as e:
            failed += 1
            print(f"{prefix} request error: {e}")
            continue

        if response.status_code == HTTPStatus.CREATED:
            print(f"{prefix} {payload['type']:<18} user={payload['user']}")
            continue

        failed += 1
        print(f"{prefix} {response.status_code} {_error_message(response)}")
        # Every following request would fail the same way
        if response.status_code == HTTPStatus.UNAUTHORIZED:
            print("Stopping: the session was not accepted (cookies not sent?).")
            return failed + len(payloads) - number
        if response.status_code == HTTPStatus.FORBIDDEN:
            print("Stopping: the user needs the analyst or admin role.")
            return failed + len(payloads) - number

    return failed


# CLI
def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Send fake security events to a running SentinelHub API."
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"API URL (default: {DEFAULT_BASE_URL})",
    )
    parser.add_argument(
        "--email", required=True, help="email of an analyst or admin user"
    )
    parser.add_argument(
        "--count",
        type=int,
        default=10,
        help="number of random events to send (default: 10)",
    )
    parser.add_argument(
        "--brute-force",
        action="store_true",
        help=f"send {BRUTE_FORCE_ATTEMPTS} login_failed events for the same user "
        "instead of random events",
    )
    parser.add_argument("--seed", type=int, help="seed to repeat the same events")
    arguments = parser.parse_args()

    if arguments.count < 1:
        parser.error("--count must be at least 1")
    return arguments


def main() -> None:
    arguments = _parse_arguments()
    password = os.environ.get(PASSWORD_ENV_VAR) or getpass.getpass("Password: ")

    if arguments.seed is not None:
        random.seed(arguments.seed)
        Faker.seed(arguments.seed)
    fake = _create_faker()

    payloads = (
        _brute_force_payloads(fake)
        if arguments.brute_force
        else _random_payloads(fake, arguments.count)
    )

    with httpx.Client(base_url=arguments.base_url, timeout=10) as client:
        _check_health(client)
        _login(client, arguments.email, password)
        failed = _send_events(client, payloads)

    print(f"\nSent: {len(payloads) - failed}  Failed: {failed}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
