"""Contract and authorization tests for the cross-module lifecycle view."""

from datetime import UTC, datetime

import pytest

from app.models.sales import Customer, SalesOrder, SalesOrderStatusEnum


@pytest.mark.asyncio
async def test_lifecycle_requires_authentication(client, db_session):
    response = await client.get("/api/mto/sales-orders/1/lifecycle")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_lifecycle_returns_linked_stage_contract(client, db_session, auth_headers):
    customer = Customer(
        name="Lifecycle Customer",
        email="lifecycle@example.com",
        phone="+1-555-0100",
        street_address="1 Factory Road",
        city="Colombo",
        is_active=True,
    )
    db_session.add(customer)
    await db_session.flush()
    order = SalesOrder(
        customer_id=customer.id,
        total_amount=1250,
        status=SalesOrderStatusEnum.PENDING,
        delivery_date=datetime(2026, 8, 1, tzinfo=UTC),
    )
    db_session.add(order)
    await db_session.commit()

    response = await client.get(
        f"/api/mto/sales-orders/{order.id}/lifecycle",
        headers=auth_headers,
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["sales_order_id"] == order.id
    assert payload["customer"] == "Lifecycle Customer"
    assert [stage["key"] for stage in payload["stages"]] == [
        "rfq",
        "quotation",
        "sales_order",
        "manufacturing",
        "operations",
        "quality",
        "completion",
    ]
    assert payload["next_actions"] == [
        {
            "key": "confirm_order",
            "label": "Confirm order",
            "permission": "sales.orders.update",
            "entity": {
                "type": "sales_order",
                "id": order.id,
                "reference": f"SO-{order.id:05d}",
            },
        }
    ]


@pytest.mark.asyncio
async def test_sales_order_collection_supports_v2_pagination(client, db_session, auth_headers):
    customer = Customer(
        name="Paged Customer",
        email="paged@example.com",
        phone="+1-555-0101",
        street_address="2 Factory Road",
        city="Colombo",
        is_active=True,
    )
    db_session.add(customer)
    await db_session.flush()
    db_session.add_all([
        SalesOrder(customer_id=customer.id, total_amount=value, status=SalesOrderStatusEnum.PENDING)
        for value in (100, 200, 300)
    ])
    await db_session.commit()

    response = await client.get(
        "/api/sales/orders/?page=2&page_size=2&sort_by=total_amount&sort_order=asc",
        headers=auth_headers,
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 3
    assert payload["page"] == 2
    assert payload["page_size"] == 2
    assert [float(item["total_amount"]) for item in payload["items"]] == [300.0]
