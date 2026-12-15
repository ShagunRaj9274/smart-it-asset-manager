from conftest import days


# ---------------------------------------------------------------- creation rules
def test_new_asset_defaults_to_available(make_asset):
    asset = make_asset()
    assert asset["asset_status"] == "Available"
    assert asset["assigned_employee"] is None
    assert asset["purchase_price"] == 85000.0


def test_asset_code_must_be_unique(client, make_asset):
    make_asset(asset_code="AST-DUP")
    res = client.post(
        "/assets",
        json={
            "asset_code": "ast-dup", "asset_name": "X", "asset_category": "Monitor", "brand": "LG", "model": "M",
            "serial_number": "UNIQUE-1", "purchase_date": days(-5), "purchase_price": "100",
            "warranty_expiry_date": days(300),
        },
    )
    assert res.status_code == 409
    assert res.json()["error"]["details"][0]["field"] == "asset_code"


def test_price_must_be_positive(client):
    res = client.post(
        "/assets",
        json={
            "asset_code": "AST-P0", "asset_name": "X", "asset_category": "Monitor", "brand": "LG", "model": "M",
            "serial_number": "SN-P0", "purchase_date": days(-5), "purchase_price": "0",
            "warranty_expiry_date": days(300),
        },
    )
    assert res.status_code == 422
    assert res.json()["error"]["details"][0]["field"] == "purchase_price"


def test_warranty_cannot_precede_purchase(client):
    res = client.post(
        "/assets",
        json={
            "asset_code": "AST-W1", "asset_name": "X", "asset_category": "Monitor", "brand": "LG", "model": "M",
            "serial_number": "SN-W1", "purchase_date": days(-5), "purchase_price": "100",
            "warranty_expiry_date": days(-6),
        },
    )
    assert res.status_code == 422
    assert "Warranty expiry date cannot be earlier" in res.json()["error"]["message"]


def test_invalid_category_rejected(client):
    res = client.post(
        "/assets",
        json={
            "asset_code": "AST-C1", "asset_name": "X", "asset_category": "Toaster", "brand": "LG", "model": "M",
            "serial_number": "SN-C1", "purchase_date": days(-5), "purchase_price": "100",
            "warranty_expiry_date": days(10),
        },
    )
    assert res.status_code == 422


# ---------------------------------------------------------------- assignment rules
def test_assign_and_unassign_flow(client, make_asset, make_employee):
    asset, emp = make_asset(), make_employee()

    res = client.post(f"/assets/{asset['id']}/assign", json={"employee_id": emp["id"]})
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["asset_status"] == "Assigned"
    assert data["assigned_employee"]["id"] == emp["id"]
    assert len(data["assignment_history"]) == 1

    assigned = client.get(f"/employees/{emp['id']}/assets").json()["data"]
    assert [a["id"] for a in assigned] == [asset["id"]]

    res = client.post(f"/assets/{asset['id']}/unassign")
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["asset_status"] == "Available"
    assert data["assigned_employee"] is None
    assert data["assignment_history"][0]["unassigned_at"] is not None
    assert client.get(f"/employees/{emp['id']}/assets").json()["data"] == []


def test_cannot_assign_to_inactive_employee(client, make_asset, make_employee):
    asset, emp = make_asset(), make_employee(employment_status="Inactive")
    res = client.post(f"/assets/{asset['id']}/assign", json={"employee_id": emp["id"]})
    assert res.status_code == 422
    assert "Only active employees" in res.json()["error"]["message"]


def test_cannot_assign_maintenance_or_retired(client, make_asset, make_employee):
    emp = make_employee()
    for status in ("Under Maintenance", "Retired"):
        asset = make_asset(asset_status=status)
        res = client.post(f"/assets/{asset['id']}/assign", json={"employee_id": emp["id"]})
        assert res.status_code == 409, status


def test_cannot_assign_to_two_employees(client, make_asset, make_employee):
    asset, a, b = make_asset(), make_employee(), make_employee()
    assert client.post(f"/assets/{asset['id']}/assign", json={"employee_id": a["id"]}).status_code == 200
    res = client.post(f"/assets/{asset['id']}/assign", json={"employee_id": b["id"]})
    assert res.status_code == 409
    assert "already assigned" in res.json()["error"]["message"]


def test_unassign_unassigned_asset_conflicts(client, make_asset):
    asset = make_asset()
    assert client.post(f"/assets/{asset['id']}/unassign").status_code == 409


def test_assign_unknown_ids(client, make_asset, make_employee):
    asset, emp = make_asset(), make_employee()
    assert client.post("/assets/9999/assign", json={"employee_id": emp["id"]}).status_code == 404
    assert client.post(f"/assets/{asset['id']}/assign", json={"employee_id": 9999}).status_code == 404


def test_assign_at_creation(make_asset, make_employee):
    emp = make_employee()
    asset = make_asset(assigned_employee_id=emp["id"])
    assert asset["asset_status"] == "Assigned"
    assert asset["assigned_employee"]["id"] == emp["id"]


# ---------------------------------------------------------------- updates
def test_update_asset_details_and_status(client, make_asset):
    asset = make_asset()
    res = client.patch(f"/assets/{asset['id']}", json={"notes": "Screen replaced", "asset_status": "Under Maintenance"})
    assert res.status_code == 200
    assert res.json()["data"]["asset_status"] == "Under Maintenance"
    assert res.json()["data"]["notes"] == "Screen replaced"


def test_cannot_set_assigned_status_directly(client, make_asset):
    asset = make_asset()
    assert client.patch(f"/assets/{asset['id']}", json={"asset_status": "Assigned"}).status_code == 422


def test_status_change_blocked_while_assigned(client, make_asset, make_employee):
    asset, emp = make_asset(), make_employee()
    client.post(f"/assets/{asset['id']}/assign", json={"employee_id": emp["id"]})
    res = client.patch(f"/assets/{asset['id']}", json={"asset_status": "Retired"})
    assert res.status_code == 409


def test_patch_validates_merged_dates(client, make_asset):
    asset = make_asset(purchase_date=days(-100), warranty_expiry_date=days(100))
    res = client.patch(f"/assets/{asset['id']}", json={"warranty_expiry_date": days(-200)})
    assert res.status_code == 422


# ---------------------------------------------------------------- list / filter / sort
def test_filters_search_and_sort(client, make_asset, make_employee):
    emp = make_employee()
    make_asset(asset_name="Cheap Mouse", asset_category="Accessories", purchase_price="999.00", serial_number="MOUSE-1")
    make_asset(asset_name="Big Monitor", asset_category="Monitor", purchase_price="45000.00")
    laptop = make_asset(asset_name="Dev Laptop", purchase_price="150000.00")
    client.post(f"/assets/{laptop['id']}/assign", json={"employee_id": emp["id"]})

    by_cat = client.get("/assets", params={"category": "Monitor"}).json()
    assert by_cat["meta"]["total"] == 1

    by_status = client.get("/assets", params={"status": "Assigned"}).json()
    assert [a["asset_name"] for a in by_status["data"]] == ["Dev Laptop"]

    by_emp = client.get("/assets", params={"assigned_employee_id": emp["id"]}).json()
    assert by_emp["meta"]["total"] == 1

    by_serial = client.get("/assets", params={"search": "mouse-1"}).json()
    assert by_serial["data"][0]["asset_name"] == "Cheap Mouse"

    asc = client.get("/assets", params={"sort_by": "purchase_price", "sort_order": "asc"}).json()["data"]
    prices = [a["purchase_price"] for a in asc]
    assert prices == sorted(prices)

    assert client.get("/assets", params={"sort_by": "hacker"}).status_code == 422


def test_pagination_meta(client, make_asset):
    for _ in range(5):
        make_asset()
    body = client.get("/assets", params={"page": 2, "page_size": 2}).json()
    assert body["meta"] == {"page": 2, "page_size": 2, "total": 5, "total_pages": 3}
    assert len(body["data"]) == 2


def test_csv_export(client, make_asset):
    make_asset(asset_name="Exported Laptop")
    res = client.get("/assets/export")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/csv")
    assert "Exported Laptop" in res.text
