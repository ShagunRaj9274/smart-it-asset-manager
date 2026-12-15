from datetime import date

from conftest import days


def test_create_subscription_with_computed_fields(make_subscription):
    sub = make_subscription(subscription_cost="24000", billing_cycle="Yearly", total_licenses=20, used_licenses=12)
    assert sub["monthly_equivalent_cost"] == 2000.0
    assert sub["annual_equivalent_cost"] == 24000.0
    assert sub["unused_licenses"] == 8
    assert sub["license_utilization"] == 60.0
    assert sub["low_utilization"] is False
    assert sub["estimated_unused_license_cost"] == 800.0
    assert sub["included_in_expenses"] is True


def test_validation_rules(client):
    base = {
        "subscription_name": "X", "service_provider": "Y", "subscription_category": "Security",
        "subscription_cost": "100", "billing_cycle": "Monthly", "subscription_start_date": days(-10),
        "next_renewal_date": days(10), "total_licenses": 5, "used_licenses": 1,
    }
    assert client.post("/subscriptions", json=base | {"subscription_cost": "0"}).status_code == 422
    assert client.post("/subscriptions", json=base | {"total_licenses": 0}).status_code == 422
    res = client.post("/subscriptions", json=base | {"used_licenses": 6})
    assert res.status_code == 422 and "cannot exceed" in res.json()["error"]["message"]
    res = client.post("/subscriptions", json=base | {"next_renewal_date": days(-20)})
    assert res.status_code == 422 and "cannot be earlier" in res.json()["error"]["message"]
    assert client.post("/subscriptions", json=base | {"billing_cycle": "Weekly"}).status_code == 422
    assert client.post("/subscriptions", json=base | {"unknown_field": 1}).status_code == 422


def test_patch_checks_merged_license_counts(client, make_subscription):
    sub = make_subscription(total_licenses=10, used_licenses=8)
    res = client.patch(f"/subscriptions/{sub['id']}", json={"total_licenses": 5})
    assert res.status_code == 422
    res = client.patch(f"/subscriptions/{sub['id']}", json={"used_licenses": 10})
    assert res.status_code == 200 and res.json()["data"]["license_utilization"] == 100.0


def test_update_cost_status_and_auto_renewal(client, make_subscription):
    sub = make_subscription()
    res = client.patch(
        f"/subscriptions/{sub['id']}",
        json={"subscription_cost": "12500.50", "auto_renewal": False, "subscription_status": "Cancelled"},
    )
    data = res.json()["data"]
    assert res.status_code == 200
    assert data["subscription_cost"] == 12500.5
    assert data["auto_renewal"] is False
    assert data["included_in_expenses"] is False


def test_renewal_uses_calendar_months_and_records_history(client, make_subscription):
    sub = make_subscription(
        billing_cycle="Quarterly", subscription_start_date="2026-01-01", next_renewal_date="2027-01-15"
    )
    res = client.post(f"/subscriptions/{sub['id']}/renew")
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["next_renewal_date"] == "2027-04-15"
    assert len(data["renewal_history"]) == 1
    assert data["renewal_history"][0]["previous_renewal_date"] == "2027-01-15"
    assert "renewed" in res.json()["message"]

    client.post(f"/subscriptions/{sub['id']}/renew")
    assert client.get(f"/subscriptions/{sub['id']}").json()["data"]["next_renewal_date"] == "2027-07-15"


def test_month_end_renewal(client, make_subscription):
    sub = make_subscription(subscription_start_date="2026-01-01", next_renewal_date="2027-01-31")
    data = client.post(f"/subscriptions/{sub['id']}/renew").json()["data"]
    assert date.fromisoformat(data["next_renewal_date"]) == date(2027, 2, 28)


def test_only_active_can_be_renewed(client, make_subscription):
    for status in ("Expired", "Cancelled"):
        sub = make_subscription(subscription_status=status)
        res = client.post(f"/subscriptions/{sub['id']}/renew")
        assert res.status_code == 409


def test_filters_and_sorting(client, make_subscription):
    make_subscription(billing_cycle="Monthly", subscription_cost="5000")
    make_subscription(billing_cycle="Yearly", subscription_cost="120000")
    make_subscription(billing_cycle="Monthly", subscription_status="Cancelled")
    make_subscription(total_licenses=10, used_licenses=2)

    res = client.get("/subscriptions", params={"status": "Active", "billing_cycle": "Monthly"}).json()
    assert res["meta"]["total"] == 2

    low = client.get("/subscriptions", params={"low_utilization": "true"}).json()
    assert low["meta"]["total"] == 1 and low["data"][0]["low_utilization"] is True

    by_monthly = client.get(
        "/subscriptions", params={"sort_by": "monthly_equivalent_cost", "sort_order": "desc", "status": "Active"}
    ).json()["data"]
    values = [s["monthly_equivalent_cost"] for s in by_monthly]
    assert values == sorted(values, reverse=True)


def test_unknown_subscription_404(client):
    assert client.get("/subscriptions/424242").status_code == 404
    assert client.post("/subscriptions/424242/renew").status_code == 404
