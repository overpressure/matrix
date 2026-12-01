# SPDX-License-Identifier: Unlicense
"""The one-time login: a token that does not expire, refused otherwise, printed alone on standard output."""

from __future__ import annotations

import contextlib
import io
import unittest
from typing import Any
from unittest.mock import patch

from matrix_space import login
from matrix_space.api import MatrixError

USER = "@bot:matrix.org"


class FakeLoginServer:
    """A homeserver's login, logout and whoami, with what the tests make it answer."""

    def __init__(self, reply: dict[str, Any] | None = None) -> None:
        self.reply = {"user_id": USER, "access_token": "mct_new", "device_id": login.DEVICE_ID, **(reply or {})}
        self.logins: list[tuple[str, str, str]] = []
        self.logged_out: list[str] = []
        self.owner = USER

    def connect(self, token: str | None) -> FakeClient:
        return FakeClient(self, token)


class FakeClient:
    """One connection to the fake server, as one token (None: not logged in)."""

    def __init__(self, server: FakeLoginServer, token: str | None) -> None:
        self.server = server
        self.token = token

    def login(self, user: str, password: str, device_id: str, display_name: str) -> dict[str, Any]:  # noqa: ARG002  # Api's signature
        if self.token is not None:
            message = "logged in already"
            raise AssertionError(message)
        if password != "pw-7f3a":  # noqa: S105  # the test's password
            message = "POST /login: 403 M_FORBIDDEN Invalid username or password"
            raise MatrixError(message)
        self.server.logins.append((user, password, device_id))
        return dict(self.server.reply)

    def logout(self) -> None:
        self.server.logged_out.append(str(self.token))

    def whoami(self) -> str:
        return self.server.owner


class LoginTests(unittest.TestCase):
    def run_main(self, server: FakeLoginServer, argv: list[str], password: str = "pw-7f3a") -> tuple[int, str, str]:  # noqa: S107  # the test's password
        out, err = io.StringIO(), io.StringIO()
        with (
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
            patch("sys.stdin", io.StringIO(USER + "\n")),
        ):
            code = login.main(argv, ask=lambda _prompt: password, connect=server.connect)
        return code, out.getvalue(), err.getvalue()

    def test_prints_only_the_token_on_standard_output(self):
        server = FakeLoginServer()
        code, out, err = self.run_main(server, [])
        self.assertEqual(code, 0)
        self.assertEqual(out, "mct_new\n")  # alone, so it can be piped into gh secret set
        self.assertNotIn("pw-7f3a", out + err)
        self.assertIn("does not expire", err)
        self.assertEqual(server.logins, [(USER, "pw-7f3a", "overpressure-github")])
        self.assertEqual(server.logged_out, [])

    def test_takes_the_account_and_the_device_from_the_command_line(self):
        server = FakeLoginServer()
        code, _out, _err = self.run_main(server, ["--user", "@other:matrix.org", "--device", "test-device"])
        self.assertEqual(code, 0)
        self.assertEqual(server.logins, [("@other:matrix.org", "pw-7f3a", "test-device")])

    def test_refuses_an_expiring_token_and_ends_its_session(self):
        for reply in ({"expires_in_ms": 300000}, {"refresh_token": "mcr_x"}):
            with self.subTest(reply):
                server = FakeLoginServer(reply)
                code, out, err = self.run_main(server, [])
                self.assertEqual(code, login.FAILED)
                self.assertEqual(out, "")
                self.assertIn("expires", err)
                self.assertEqual(server.logged_out, ["mct_new"])

    def test_a_wrong_password_or_a_token_of_another_account_prints_nothing(self):
        code, out, err = self.run_main(FakeLoginServer(), [], password="wrong")  # noqa: S106  # the test's password
        self.assertEqual((code, out), (login.FAILED, ""))
        self.assertIn("M_FORBIDDEN", err)
        server = FakeLoginServer()
        server.owner = "@someone-else:matrix.org"
        code, out, err = self.run_main(server, [])
        self.assertEqual((code, out), (login.FAILED, ""))
        self.assertIn("belongs to @someone-else", err)
        server = FakeLoginServer({"access_token": ""})
        self.assertEqual(self.run_main(server, [])[:2], (login.FAILED, ""))


if __name__ == "__main__":
    unittest.main()
