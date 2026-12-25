import json
from datetime import timedelta
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from rest_framework_simplejwt.tokens import AccessToken

from .conftest import PASSWORD


def request_json(method, url, payload=None, access_token=None):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"

    http_request = Request(url, data=body, headers=headers, method=method)
    try:
        with urlopen(http_request) as response:
            raw_body = response.read().decode("utf-8")
            return response.status, json.loads(raw_body) if raw_body else None
    except HTTPError as error:
        raw_body = error.read().decode("utf-8")
        try:
            parsed_body = json.loads(raw_body) if raw_body else None
        except json.JSONDecodeError:
            parsed_body = raw_body
        return error.code, parsed_body


def login_for_access_token(live_server, username, password=PASSWORD):
    status, body = request_json(
        "POST",
        f"{live_server.url}/api/auth/login",
        {"username": username, "password": password},
    )
    assert status == 200
    return body["access"]


@pytest.mark.django_db(transaction=True)
def test_login_then_authorized_endpoint_returns_200(live_server, alice):
    access_token = login_for_access_token(live_server, "alice")

    status, body = request_json(
        "GET",
        f"{live_server.url}/api/invoices",
        access_token=access_token,
    )

    assert status == 200
    assert body["domain"] == "branch_tehran"


@pytest.mark.django_db(transaction=True)
def test_user_without_invoice_permission_gets_403(live_server, bob):
    access_token = login_for_access_token(live_server, "bob")

    status, _ = request_json(
        "GET",
        f"{live_server.url}/api/invoices",
        access_token=access_token,
    )

    assert status == 403


@pytest.mark.django_db(transaction=True)
def test_invalid_access_token_gets_401(live_server):
    status, _ = request_json(
        "GET",
        f"{live_server.url}/api/invoices",
        access_token="not-a-valid-jwt",
    )

    assert status == 401


@pytest.mark.django_db(transaction=True)
def test_expired_access_token_gets_401(live_server, alice):
    expired_token = AccessToken.for_user(alice)
    expired_token.set_exp(lifetime=timedelta(seconds=-1))

    status, _ = request_json(
        "GET",
        f"{live_server.url}/api/invoices",
        access_token=str(expired_token),
    )

    assert status == 401
