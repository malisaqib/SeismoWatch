"""Open every page and use the main forms, with the pages calling the real API code."""

from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest

UI = Path(__file__).resolve().parent.parent / "ui"


@pytest.fixture
def open_page(client, monkeypatch):
    def send(method, url, **kwargs):
        kwargs.pop("timeout")
        response = client.request(method, url, **kwargs)
        response.ok = response.status_code < 400
        return response

    monkeypatch.setattr(requests, "request", send)
    monkeypatch.syspath_prepend(str(UI))

    def open_and_check(name):
        page = AppTest.from_file(str(UI / name), default_timeout=30).run()
        assert not page.exception
        assert not page.error
        return page

    return open_and_check


def by_label(elements, label):
    return next(element for element in elements if element.label == label)


@pytest.mark.parametrize("name", ["Home.py", "pages/1_Disasters.py", "pages/2_Map.py", "pages/9_Audit.py"])
def test_page_opens(open_page, name):
    open_page(name)


def test_declare_a_disaster_then_find_it(open_page, client):
    page = open_page("pages/1_Disasters.py")
    by_label(page.text_input, "Name").input("Quetta tremor")
    by_label(page.text_input, "District").input("Quetta")
    by_label(page.text_input, "Tehsil").input("Quetta City")
    by_label(page.button, "Declare disaster").click()
    page.run()
    assert not page.exception
    assert [message.value for message in page.success] == ["Quetta tremor declared."]
    assert "Quetta tremor" in [row["disaster_name"] for row in client.get("/disasters").json()]


def test_missing_name_is_explained(open_page):
    page = open_page("pages/1_Disasters.py")
    by_label(page.button, "Declare disaster").click()
    page.run()
    assert "Enter the name, district and tehsil." in [error.value for error in page.error]


@pytest.mark.parametrize(
    "action, button",
    [
        ("Update disaster", "Save changes"),
        ("Update a place", "Save place"),
        ("Update a camp", "Save camp"),
    ],
)
def test_update_forms_save(open_page, action, button):
    page = open_page("pages/1_Disasters.py")
    by_label(page.selectbox, "Disaster").select(2)
    page.run()
    by_label(page.radio, "What do you want to do?").set_value(action)
    page.run()
    by_label(page.button, button).click()
    page.run()
    assert not page.exception
    assert not page.error
    assert len(page.success) == 1
