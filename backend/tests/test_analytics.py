from datetime import date, timedelta

import pytest


def get_analytics(client, **params):
    response = client.get("/api/analytics", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def by_category(series):
    return {s["category_id"]: s for s in series}


def points(series):
    return {p["date"]: p["value"] for p in series["points"]}


def test_analytics_requires_auth(client):
    assert client.get("/api/analytics").status_code == 401


def test_analytics_empty_data(client, signup):
    signup(client)
    data = get_analytics(client)
    assert data["total"] == []
    assert data["profit_absolute"] == []
    assert data["profit_relative"] == []
    assert data["cumulative"] == []


def test_profit_formula_and_all_categories_line(
    client, signup, create_category, create_record
):
    signup(client)
    stocks = create_category(client, "Stocks", "#111111")
    bonds = create_category(client, "Bonds", "#222222")

    create_record(
        client, stocks["id"], date="2026-03-01", balance=100, deposit=20, withdrawal=5
    )
    create_record(client, stocks["id"], date="2026-03-02", balance=130)
    create_record(client, bonds["id"], date="2026-03-01", balance=200)
    create_record(client, bonds["id"], date="2026-03-02", balance=190)

    data = get_analytics(client, **{"from": "2026-03-01", "to": "2026-03-02"})
    assert data["period"]["from"] == "2026-03-01"
    assert data["period"]["to"] == "2026-03-02"

    assert points({"points": data["total"]}) == {
        "2026-03-01": pytest.approx(300),
        "2026-03-02": pytest.approx(320),
    }

    abs_series = by_category(data["profit_absolute"])
    assert points(abs_series[stocks["id"]]) == {
        "2026-03-01": pytest.approx(0),
        "2026-03-02": pytest.approx(15),
    }
    assert points(abs_series[bonds["id"]]) == {
        "2026-03-01": pytest.approx(0),
        "2026-03-02": pytest.approx(-10),
    }
    all_abs = abs_series[0]
    assert all_abs["name"] == "Все категории"
    assert all_abs["color"] == "#000000"
    assert points(all_abs) == {
        "2026-03-01": pytest.approx(0),
        "2026-03-02": pytest.approx(5),
    }

    rel_series = by_category(data["profit_relative"])
    assert points(rel_series[stocks["id"]]) == {
        "2026-03-01": pytest.approx(0),
        "2026-03-02": pytest.approx(15 / 130),
    }
    assert points(rel_series[bonds["id"]]) == {
        "2026-03-01": pytest.approx(0),
        "2026-03-02": pytest.approx(-10 / 190),
    }
    assert points(rel_series[0]) == {
        "2026-03-01": pytest.approx(0),
        "2026-03-02": pytest.approx(5 / 320),
    }

    cum_series = by_category(data["cumulative"])
    assert points(cum_series[stocks["id"]]) == {
        "2026-03-01": pytest.approx(0),
        "2026-03-02": pytest.approx(15),
    }
    assert points(cum_series[bonds["id"]]) == {
        "2026-03-01": pytest.approx(0),
        "2026-03-02": pytest.approx(-10),
    }
    assert points(cum_series[0]) == {
        "2026-03-01": pytest.approx(0),
        "2026-03-02": pytest.approx(5),
    }


def test_profit_uses_previous_record_outside_period(
    client, signup, create_category, create_record
):
    signup(client)
    category = create_category(client)
    create_record(client, category["id"], date="2026-02-01", balance=100)
    create_record(client, category["id"], date="2026-02-05", balance=108)

    data = get_analytics(client, **{"from": "2026-02-05", "to": "2026-02-05"})
    assert points({"points": data["total"]}) == {"2026-02-05": pytest.approx(108)}

    abs_series = by_category(data["profit_absolute"])
    assert points(abs_series[category["id"]]) == {"2026-02-05": pytest.approx(8)}
    assert points(abs_series[0]) == {"2026-02-05": pytest.approx(8)}

    cum_series = by_category(data["cumulative"])
    assert points(cum_series[category["id"]]) == {"2026-02-05": pytest.approx(8)}


def test_analytics_interpolates_missing_days(
    client, signup, create_category, create_record
):
    signup(client)
    category = create_category(client)
    create_record(client, category["id"], date="2026-04-01", balance=100)
    create_record(client, category["id"], date="2026-04-04", balance=110)

    data = get_analytics(client, **{"from": "2026-04-01", "to": "2026-04-04"})
    expected_dates = {"2026-04-01", "2026-04-02", "2026-04-03", "2026-04-04"}

    assert set(points({"points": data["total"]})) == expected_dates
    assert points({"points": data["total"]}) == {
        "2026-04-01": pytest.approx(100),
        "2026-04-02": pytest.approx(100 + 10 / 3),
        "2026-04-03": pytest.approx(100 + 20 / 3),
        "2026-04-04": pytest.approx(110),
    }

    abs_series = by_category(data["profit_absolute"])
    assert set(points(abs_series[category["id"]])) == expected_dates
    assert points(abs_series[category["id"]]) == {
        "2026-04-01": pytest.approx(0),
        "2026-04-02": pytest.approx(10 / 3),
        "2026-04-03": pytest.approx(20 / 3),
        "2026-04-04": pytest.approx(10),
    }
    assert points(abs_series[0]) == points(abs_series[category["id"]])

    rel_series = by_category(data["profit_relative"])
    assert set(points(rel_series[category["id"]])) == expected_dates
    assert points(rel_series[category["id"]]) == {
        "2026-04-01": pytest.approx(0),
        "2026-04-02": pytest.approx(10 / 330),
        "2026-04-03": pytest.approx(20 / 330),
        "2026-04-04": pytest.approx(10 / 110),
    }

    cum_series = by_category(data["cumulative"])
    assert points(cum_series[category["id"]]) == {
        "2026-04-01": pytest.approx(0),
        "2026-04-02": pytest.approx(10 / 3),
        "2026-04-03": pytest.approx(20 / 3),
        "2026-04-04": pytest.approx(10),
    }
    assert points(cum_series[0]) == points(cum_series[category["id"]])


def test_relative_profit_handles_zero_balance(
    client, signup, create_category, create_record
):
    signup(client)
    category = create_category(client)
    create_record(client, category["id"], date="2026-05-01", balance=0)
    create_record(client, category["id"], date="2026-05-02", balance=0)

    data = get_analytics(client, **{"from": "2026-05-01", "to": "2026-05-02"})
    rel_series = by_category(data["profit_relative"])
    assert points(rel_series[category["id"]]) == {
        "2026-05-01": pytest.approx(0),
        "2026-05-02": pytest.approx(0),
    }


@pytest.mark.parametrize(
    "preset",
    [
        "this_week",
        "this_month",
        "this_year",
        "last_7_days",
        "last_30_days",
        "last_365_days",
        "all_time",
    ],
)
def test_period_presets(client, signup, preset):
    signup(client)
    today = date.today()
    expected_from = {
        "this_week": today - timedelta(days=today.weekday()),
        "this_month": today.replace(day=1),
        "this_year": today.replace(month=1, day=1),
        "last_7_days": today - timedelta(days=6),
        "last_30_days": today - timedelta(days=29),
        "last_365_days": today - timedelta(days=364),
        "all_time": date.min,
    }[preset]

    data = get_analytics(client, preset=preset)
    period = data["period"]
    assert period["preset"] == preset
    assert date.fromisoformat(period["from"]) == expected_from
    assert date.fromisoformat(period["to"]) == today


def test_period_defaults_custom_bounds_and_unknown_preset(client, signup):
    signup(client)
    today = date.today()

    unknown = client.get("/api/analytics", params={"preset": "nope"})
    assert unknown.status_code == 422

    default = get_analytics(client)
    assert default["period"]["preset"] is None
    assert default["period"]["from"] == (today - timedelta(days=29)).isoformat()
    assert default["period"]["to"] == today.isoformat()

    custom = get_analytics(client, **{"from": "2026-01-02", "to": "2026-01-05"})
    assert custom["period"]["from"] == "2026-01-02"
    assert custom["period"]["to"] == "2026-01-05"

    only_from = get_analytics(client, **{"from": "2026-01-02"})
    assert only_from["period"]["from"] == "2026-01-02"
    assert only_from["period"]["to"] == today.isoformat()
