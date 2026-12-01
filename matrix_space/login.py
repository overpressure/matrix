# SPDX-License-Identifier: Unlicense
"""Log the bot in once and print an access token that does not expire, for the workflows' secret.

    uv run python -m matrix_space.login | gh secret set MATRIX_ACCESS_TOKEN --env matrix --repo overpressure/matrix

It asks for the bot's account and password (the password is not shown and goes nowhere but the login), logs
in with a password as the device overpressure-github, and prints the token alone on standard output, so it can
go straight into the secret without appearing on screen. Everything else goes to standard error.

matrix.org's logins go through MAS: a password login that asks for no refresh token gets a token without an
expiry, while Element's own session token is renewed by Element and dies within a day once copied out. The
helper refuses an expiring token and ends its session. Logging in again as the same device ends the session
of the token before it; so does signing that session out, or changing the bot's password.
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from matrix_space.api import Api, MatrixError
from matrix_space.config import ConfigError, load

if TYPE_CHECKING:
    from collections.abc import Callable

#: The settings, next to this package.
CONFIG = Path(__file__).resolve().parent.parent / "config"
#: The device the workflows' session is: logging in again as it replaces that session.
DEVICE_ID = "overpressure-github"
DISPLAY_NAME = "overpressure's GitHub workflows"
FAILED = 1


class Client(Protocol):
    """What the helper needs of the server: matrix_space.api.Api, or the tests' fake."""

    def login(self, user: str, password: str, device_id: str, display_name: str) -> dict[str, Any]:
        """Log in and return the server's answer."""
        ...

    def logout(self) -> None:
        """End the session."""
        ...

    def whoami(self) -> str:
        """Return the account's user ID."""
        ...


def log_in(connect: Callable[[str | None], Client], user: str, password: str, device_id: str) -> str:
    """Log @p user in as @p device_id and return a token that does not expire; refuse any other.

    @p connect returns a client for a token (None to log in). The token is checked by asking whose it is.
    """
    reply = connect(None).login(user, password, device_id, DISPLAY_NAME)
    token = str(reply.get("access_token") or "")
    if not token:
        message = "the server's answer has no access token"
        raise MatrixError(message)
    session = connect(token)
    if "expires_in_ms" in reply or reply.get("refresh_token"):
        session.logout()  # a token that expires is of no use to the workflows
        message = (
            "the server gave a token that expires (expires_in_ms or a refresh token in its answer); "
            "its session is ended, and nothing is printed"
        )
        raise MatrixError(message)
    owner = session.whoami()
    if owner != reply.get("user_id"):
        message = f"the new token belongs to {owner}, not {reply.get('user_id')}"
        raise MatrixError(message)
    return token


def main(
    argv: list[str] | None = None,
    *,
    ask: Callable[[str], str] = getpass.getpass,
    connect: Callable[[str | None], Client] | None = None,
) -> int:
    """Log in, check the token and print it; @p ask and @p connect are the tests' way in."""
    parser = argparse.ArgumentParser(prog="python -m matrix_space.login", description=__doc__.split("\n\n")[0])
    parser.add_argument("--user", help="the bot's account, e.g. @overpressure-goggles:matrix.org (default: asked)")
    parser.add_argument("--device", default=DEVICE_ID, help=f"the session's device ID (default: {DEVICE_ID})")
    parser.add_argument("--config", type=Path, default=CONFIG, metavar="DIR", help="the settings (default: config/)")
    args = parser.parse_args(argv)
    try:
        if connect is None:
            homeserver = os.environ.get("MATRIX_HOMESERVER") or load(args.config).homeserver

            def connect(token: str | None) -> Client:
                return Api(homeserver, token)

        if args.user:
            user = args.user
        else:
            print("The bot's account (e.g. @overpressure-goggles:matrix.org): ", end="", file=sys.stderr, flush=True)
            user = sys.stdin.readline().strip()
        password = ask("Its password (not shown): ")
        token = log_in(connect, user, password, args.device)
    except (ConfigError, MatrixError) as e:
        print(f"error: {e}", file=sys.stderr)
        return FAILED
    print(token)
    print(
        f"Logged in as the device {args.device}: the token on standard output does not expire. It belongs in the "
        "secret MATRIX_ACCESS_TOKEN of the environment matrix (piped into gh secret set, it never shows).",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
