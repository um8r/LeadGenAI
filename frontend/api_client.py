"""Thin HTTP client the Streamlit app uses to talk to the FastAPI backend.
Keeping this separate keeps app.py focused on UI/layout."""
import os

import requests
import streamlit as st

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")
TIMEOUT = 30


def _handle(resp: requests.Response):
    try:
        resp.raise_for_status()
    except requests.HTTPError as exc:
        detail = ""
        try:
            detail = resp.json().get("detail", "")
        except Exception:
            pass
        st.error(f"Request failed: {detail or exc}")
        return None
    if resp.status_code == 204 or not resp.content:
        return None
    return resp.json()


def get(path: str, params: dict | None = None):
    try:
        resp = requests.get(f"{BACKEND_URL}{path}", params=params, timeout=TIMEOUT)
    except requests.RequestException as exc:
        st.error(f"Could not reach the backend at {BACKEND_URL}. Is it running? ({exc})")
        return None
    return _handle(resp)


def post(path: str, json_body: dict | None = None, params: dict | None = None):
    try:
        resp = requests.post(f"{BACKEND_URL}{path}", json=json_body, params=params, timeout=TIMEOUT)
    except requests.RequestException as exc:
        st.error(f"Could not reach the backend at {BACKEND_URL}. Is it running? ({exc})")
        return None
    return _handle(resp)


def put(path: str, json_body: dict | None = None):
    try:
        resp = requests.put(f"{BACKEND_URL}{path}", json=json_body, timeout=TIMEOUT)
    except requests.RequestException as exc:
        st.error(f"Could not reach the backend at {BACKEND_URL}. Is it running? ({exc})")
        return None
    return _handle(resp)


def delete(path: str):
    try:
        resp = requests.delete(f"{BACKEND_URL}{path}", timeout=TIMEOUT)
    except requests.RequestException as exc:
        st.error(f"Could not reach the backend at {BACKEND_URL}. Is it running? ({exc})")
        return None
    return _handle(resp)


def get_csv(path: str, params: dict | None = None):
    try:
        resp = requests.get(f"{BACKEND_URL}{path}", params=params, timeout=TIMEOUT)
        resp.raise_for_status()
        return resp.content
    except requests.RequestException as exc:
        st.error(f"Export failed: {exc}")
        return None
