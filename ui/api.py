"""Calls to the SeismoWatch API."""

import os

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# 127.0.0.1, not localhost: on Windows, localhost adds about two seconds to every call.
API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
TIMEOUT_SECONDS = 15


class ApiError(Exception):
    """Its message can be shown to the user."""


def read_error(response):
    try:
        detail = response.json()["detail"]
    except (ValueError, KeyError, TypeError):
        return f"The API returned error {response.status_code}."
    if isinstance(detail, list):  # fields that failed the API's own checks
        return " ".join(f"{problem['loc'][-1]}: {problem['msg']}." for problem in detail)
    return detail


def call(method, path, **kwargs):
    token = st.session_state.get("token")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = requests.request(
            method, f"{API_BASE_URL}{path}", headers=headers, timeout=TIMEOUT_SECONDS, **kwargs
        )
    except requests.RequestException as error:
        raise ApiError(
            "Cannot reach the API. Start it with: uvicorn app.main:app --reload"
        ) from error
    if not response.ok:
        if response.status_code == 401 and token:
            # The sign-in has expired or the API restarted with a new key.
            st.session_state.pop("token", None)
            st.session_state.pop("user", None)
        raise ApiError(read_error(response))
    return response.json()


def get(path, **params):
    return call("GET", path, params={k: v for k, v in params.items() if v is not None})


def post(path, data):
    return call("POST", path, json=data)


def patch(path, data):
    return call("PATCH", path, json=data)
