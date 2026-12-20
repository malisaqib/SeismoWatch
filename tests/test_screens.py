"""Open every page and use the main forms, with the pages calling the real API code."""

from pathlib import Path

import pytest
import requests
from sign_in import signed_in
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


@pytest.mark.parametrize(
    "name",
    [
        "Home.py",
        "pages/1_Disasters.py",
        "pages/2_Map.py",
        "pages/3_Organizations.py",
        "pages/4_Programs.py",
        "pages/6_Field_Teams.py",
        "pages/7_Households.py",
        "pages/8_Reports_and_Search.py",
        "pages/9_Audit.py",
    ],
)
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


def test_sign_in_from_the_side_menu(open_page):
    page = open_page("Home.py")
    by_label(page.sidebar.text_input, "Email").input("admin@example.test")
    by_label(page.sidebar.text_input, "Password").input("seismowatch-demo")
    by_label(page.sidebar.button, "Sign in").click()
    page.run()
    assert not page.error
    assert page.session_state["user"]["role"] == "Admin"
    assert "Signed in as" in page.sidebar.markdown[0].value


def test_ngo_fields_show_before_submitting(open_page):
    page = open_page("pages/3_Organizations.py")
    labels = [element.label for element in page.text_input]
    assert "Parent authority" in labels and "Registration number" not in labels
    by_label(page.selectbox, "Organization type").select("NGO")
    page.run()
    labels = [element.label for element in page.text_input]
    assert "Registration number" in labels and "Parent authority" not in labels


def test_register_a_household_then_find_it(open_page, client):
    page = open_page("pages/7_Households.py")
    by_label(page.text_input, "Head of household").input("Screen Test Household")
    by_label(page.text_input, "Contact number").input("+92-300-5550000")
    by_label(page.text_input, "Village of origin").input("Kach")
    by_label(page.text_input, "Tehsil of origin").input("Ziarat")
    by_label(page.text_input, "District of origin").input("Ziarat")
    by_label(page.button, "Register household").click()
    page.run()
    assert not page.error
    assert "registered as" in page.success[0].value
    found = client.get("/beneficiaries", params={"search": "Screen Test Household"}).json()
    assert len(found) == 1


def test_household_with_bad_cnic_is_explained(open_page):
    page = open_page("pages/7_Households.py")
    by_label(page.text_input, "Head of household").input("Bad CNIC")
    by_label(page.text_input, "CNIC (13 digits, no dashes, optional)").input("42301-123")
    by_label(page.text_input, "Contact number").input("0300")
    by_label(page.text_input, "Village of origin").input("A")
    by_label(page.text_input, "Tehsil of origin").input("B")
    by_label(page.text_input, "District of origin").input("C")
    by_label(page.button, "Register household").click()
    page.run()
    assert "A CNIC is 13 digits with no dashes. Leave it empty if unknown." in [
        error.value for error in page.error
    ]


def test_deploy_a_field_team(open_page, client):
    page = open_page("pages/6_Field_Teams.py")
    by_label(page.text_input, "Team name").input("Screen Test Team")
    by_label(page.text_input, "Team leader").input("Test Leader")
    by_label(page.text_input, "Leader's phone").input("+92-300-5550001")
    by_label(page.button, "Deploy team").click()
    page.run()
    assert not page.error
    assert [message.value for message in page.success] == ["Screen Test Team deployed."]
    names = [row["team_name"] for row in client.get("/field-teams").json()]
    assert "Screen Test Team" in names


ALL_PAGES = sorted(["Home.py"] + [f"pages/{path.name}" for path in (UI / "pages").glob("*.py")])


@pytest.mark.parametrize("user_id, email", [(1, "admin@example.test"), (4, "edhi.coordinator@example.test")])
@pytest.mark.parametrize("name", ALL_PAGES)
def test_every_page_opens_when_signed_in(client, monkeypatch, name, user_id, email):
    def send(method, url, **kwargs):
        kwargs.pop("timeout")
        response = client.request(method, url, **kwargs)
        response.ok = response.status_code < 400
        return response

    monkeypatch.setattr(requests, "request", send)
    monkeypatch.syspath_prepend(str(UI))
    page = AppTest.from_file(str(UI / name), default_timeout=30)
    page.session_state["token"] = signed_in(user_id)["Authorization"].split(" ", 1)[1]
    page.session_state["user"] = client.get("/auth/me", headers=signed_in(user_id)).json()
    page.run()
    assert not page.exception
    assert not page.error, [error.value for error in page.error]
    assert page.session_state["user"]["email"] == email
