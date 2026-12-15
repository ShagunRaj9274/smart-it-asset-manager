from conftest import days


def test_summary_matches_brief_example_and_excludes_inactive(client, make_subscription):
    # The worked example from the brief
    make_subscription(subscription_name="Google Workspace", subscription_cost="10000", billing_cycle="Monthly",
                      total_licenses=20, used_licenses=12, next_renewal_date=days(5))
    make_subscription(subscription_name="GitHub", subscription_cost="24000", billing_cycle="Yearly",
                      total_licenses=10, used_licenses=10, next_renewal_date=days(200))
    make_subscription(subscription_name="Cloud Hosting", subscription_cost="30000", billing_cycle="Quarterly",
                      total_licenses=1, used_licenses=1, next_renewal_date=days(45))
    # Must be excluded from all recurring-expense numbers
    make_subscription(subscription_cost="99999", subscription_status="Cancelled", next_renewal_date=days(3))
    make_subscription(subscription_cost="88888", subscription_status="Expired", next_renewal_date=days(3))

    data = client.get("/dashboard/summary").json()["data"]
    subs = data["subscriptions"]
    assert subs["active"] == 3
    assert subs["monthly_expense"] == 22000.0
    assert subs["annual_expense"] == 264000.0
    assert subs["renewing_soon"] == 1  # cancelled/expired ones are ignored

    lic = data["licenses"]
    assert lic["total_unused"] == 8
    assert lic["unused_monthly_cost"] == 4000.0  # 10,000 x 8/20

    expenses = client.get("/dashboard/expenses").json()["data"]
    assert expenses["totals"]["monthly_equivalent"] == 22000.0
    assert expenses["totals"]["annual_equivalent"] == 264000.0
    assert sum(g["subscription_count"] for g in expenses["by_category"]) == 3


def test_asset_metrics_and_warranty_alerts(client, make_asset, make_employee):
    emp = make_employee()
    a1 = make_asset(purchase_price="100000", warranty_expiry_date=days(10))
    make_asset(purchase_price="50000", asset_status="Under Maintenance", warranty_expiry_date=days(400))
    make_asset(purchase_price="20000", asset_status="Retired", warranty_expiry_date=days(5))  # retired: excluded
    make_asset(purchase_price="30000", warranty_expiry_date=days(31))                        # outside window
    client.post(f"/assets/{a1['id']}/assign", json={"employee_id": emp["id"]})

    assets = client.get("/dashboard/summary").json()["data"]["assets"]
    assert assets == {
        "total": 4, "assigned": 1, "available": 1, "under_maintenance": 1, "retired": 1,
        "total_purchase_value": 200000.0, "warranty_expiring_soon": 1,
    }
    expiring = client.get("/dashboard/warranty-expiring").json()["data"]
    assert [e["id"] for e in expiring] == [a1["id"]]
    assert expiring[0]["assigned_employee_name"] == emp["employee_name"]


def test_upcoming_renewals_window(client, make_subscription):
    inside = make_subscription(next_renewal_date=days(0))
    edge = make_subscription(next_renewal_date=days(30))
    make_subscription(next_renewal_date=days(31))
    make_subscription(next_renewal_date=days(5), subscription_status="Cancelled")
    rows = client.get("/dashboard/upcoming-renewals").json()["data"]
    assert [r["id"] for r in rows] == [inside["id"], edge["id"]]
    assert rows[0]["days_until_renewal"] == 0
    assert len(client.get("/dashboard/upcoming-renewals", params={"days": 60}).json()["data"]) == 3


def test_empty_database_dashboard(client):
    data = client.get("/dashboard/summary").json()["data"]
    assert data["assets"]["total"] == 0
    assert data["subscriptions"]["monthly_expense"] == 0.0
    assert data["licenses"]["overall_utilization"] == 0.0


def test_budget_and_recommendations(client, make_subscription, make_asset, make_employee):
    make_subscription(subscription_cost="10000", total_licenses=10, used_licenses=2)  # 20% -> right-size
    emp = make_employee()
    asset = make_asset()
    client.post(f"/assets/{asset['id']}/assign", json={"employee_id": emp["id"]})
    client.patch(f"/employees/{emp['id']}", json={"employment_status": "Inactive"})

    assert client.put("/settings/budget", json={"monthly_budget": "8000"}).status_code == 200
    budget = client.get("/dashboard/summary").json()["data"]["budget"]
    assert budget["monthly_budget"] == 8000.0
    assert budget["over_budget"] is True
    assert budget["remaining"] == -2000.0

    recs = client.get("/dashboard/recommendations").json()["data"]
    types = {r["type"] for r in recs}
    assert {"reduce_licenses", "reclaim_asset"} <= types
    saving = next(r for r in recs if r["type"] == "reduce_licenses")["estimated_monthly_saving"]
    assert saving == 8000.0


def test_error_envelope_shape_for_unknown_route(client):
    res = client.get("/does-not-exist")
    assert res.status_code == 404
    assert res.json() == {"success": False, "error": {"code": "NOT_FOUND", "message": "Resource not found.", "details": []}}
