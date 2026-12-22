"""JWT behaviour: valid, independently signed, expired, tampered, forged and alg=none tokens.

Forged tokens reuse the claims of a real login token, so these tests make no assumptions
about what the app stores in `sub`. Every bad token must be answered with 401, never 500.
"""
import os
import time

import jwt


def _claims(auth_token):
    return jwt.decode(auth_token, options={"verify_signature": False})


def _signed(claims, secret=None, exp_offset=600):
    payload = {**claims, "exp": int(time.time()) + exp_offset}
    key = os.environ["SECRET_KEY"] if secret is None else secret
    return jwt.encode(payload, key, algorithm="HS256")


def _me(client, token):
    return client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})


class TestJWTTokens:
    def test_login_token_works_on_protected_route(self, client, auth_headers):
        assert client.get("/auth/me", headers=auth_headers).status_code == 200

    def test_independently_signed_token_is_accepted(self, client, auth_token):
        # Same format as a token issued before the library change: HS256, same claims.
        assert _me(client, _signed(_claims(auth_token))).status_code == 200

    def test_expired_token_returns_401(self, client, auth_token):
        assert _me(client, _signed(_claims(auth_token), exp_offset=-60)).status_code == 401

    def test_tampered_payload_returns_401(self, client, auth_token):
        header, payload, signature = auth_token.split(".")
        payload = ("A" if payload[0] != "A" else "B") + payload[1:]
        assert _me(client, f"{header}.{payload}.{signature}").status_code == 401

    def test_token_signed_with_wrong_key_returns_401(self, client, auth_token):
        forged = _signed(_claims(auth_token), secret="x" * 40)
        assert _me(client, forged).status_code == 401

    def test_alg_none_token_returns_401(self, client, auth_token):
        claims = {**_claims(auth_token), "exp": int(time.time()) + 600}
        unsigned = jwt.encode(claims, key=None, algorithm="none")
        assert _me(client, unsigned).status_code == 401
