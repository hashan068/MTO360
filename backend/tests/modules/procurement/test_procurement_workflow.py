"""
Integration tests for Procurement workflow
"""
import pytest
from datetime import date, datetime, timedelta
from httpx import AsyncClient
from app.models.procurement import ContractStatusEnum, ProcurementRFQStatusEnum, SupplierQuoteStatusEnum


@pytest.mark.asyncio
async def test_complete_procurement_workflow(
    client: AsyncClient,
    auth_headers: dict,
):
    # Step 1: Create Suppliers
    supplier_data1 = {
        "name": "Acme Supplier Inc.",
        "contact_name": "John Doe",
        "email": "john@acme.com",
        "phone": "555-0199",
        "address": "456 Supplier Way",
        "rating": 4.5,
        "is_active": True,
    }
    response = await client.post(
        "/api/inventory/suppliers/",
        json=supplier_data1,
        headers=auth_headers
    )
    assert response.status_code == 201
    supplier1 = response.json()
    supplier_id = supplier1["id"]
    assert supplier1["name"] == "Acme Supplier Inc."

    supplier_data2 = {
        "name": "Beta Supplier LLC",
        "contact_name": "Jane Smith",
        "email": "jane@beta.com",
        "phone": "555-0299",
        "address": "789 Beta Blvd",
        "rating": 4.2,
        "is_active": True,
    }
    response = await client.post(
        "/api/inventory/suppliers/",
        json=supplier_data2,
        headers=auth_headers
    )
    assert response.status_code == 201
    supplier2 = response.json()
    supplier_id2 = supplier2["id"]
    assert supplier2["name"] == "Beta Supplier LLC"

    # Step 2: Create a Component
    component_data = {
        "name": "Microcontroller chip ABC",
        "description": "High performance MCU",
        "quantity": 100,
        "reorder_level": 50,
        "reorder_quantity": 200,
        "order_quantity": 0,
        "unit_of_measure": "pcs",
        "cost": 15.50,
        "supplier_id": supplier_id
    }
    response = await client.post(
        "/api/inventory/components/",
        json=component_data,
        headers=auth_headers
    )
    assert response.status_code == 201
    component = response.json()
    component_id = component["id"]
    assert component["name"] == "Microcontroller chip ABC"

    # Step 3: Create a Supplier Contract
    contract_data = {
        "supplier_id": supplier_id,
        "start_date": date.today().isoformat(),
        "end_date": (date.today() + timedelta(days=365)).isoformat(),
        "payment_terms": "Net 30",
        "volume_discounts": [
            {
                "min_qty": 100,
                "max_qty": 499,
                "discount_pct": 5.0
            },
            {
                "min_qty": 500,
                "max_qty": 9999,
                "discount_pct": 10.0
            }
        ],
        "auto_renew": True,
        "renewal_notice_days": 60,
        "contract_file_url": "http://example.com/contracts/cnt-001.pdf",
        "pricing": [
            {
                "component_id": component_id,
                "unit_price": 15.50,
                "minimum_order_quantity": 10,
                "lead_time_days": 5,
                "effective_from": date.today().isoformat(),
                "effective_to": (date.today() + timedelta(days=365)).isoformat(),
                "is_active": True
            }
        ]
    }
    response = await client.post(
        "/api/v1/procurement/contracts",
        json=contract_data,
        headers=auth_headers
    )
    print("RESPONSE BODY:", response.json())
    assert response.status_code == 201
    contract = response.json()
    contract_id = contract["id"]
    assert contract["status"] == "draft"

    # Step 4: Verify Contract Eager Loading Properties & Custom properties
    response = await client.get(
        "/api/v1/procurement/contracts",
        headers=auth_headers
    )
    assert response.status_code == 200
    contracts = response.json()
    assert len(contracts) >= 1

    # Locate the created contract
    matched_contract = next(c for c in contracts if c["id"] == contract_id)
    assert matched_contract["supplier_name"] == "Acme Supplier Inc."
    assert matched_contract["pricing_items_count"] == 1
    assert matched_contract["days_until_expiry"] is not None
    assert matched_contract["days_until_expiry"] >= 360

    # Step 5: Activate the Contract
    response = await client.post(
        f"/api/v1/procurement/contracts/{contract_id}/activate",
        headers=auth_headers
    )
    assert response.status_code == 200
    activated_contract = response.json()
    assert activated_contract["status"] == "active"

    # Step 6: Create a Procurement RFQ
    rfq_data = {
        "component_id": component_id,
        "quantity": 500,
        "required_by_date": (date.today() + timedelta(days=30)).isoformat(),
        "closing_datetime": (datetime.now() + timedelta(days=7)).isoformat(),
        "specifications": "Technical spec for MCU chip",
        "internal_notes": "Urgent procurement for production",
        "supplier_ids": [supplier_id, supplier_id2]
    }
    response = await client.post(
        "/api/v1/procurement/rfqs",
        json=rfq_data,
        headers=auth_headers
    )
    assert response.status_code == 201
    rfq = response.json()
    rfq_id = rfq["id"]
    assert rfq["status"] == "draft"
    assert rfq["component_name"] == "Microcontroller chip ABC"

    # Step 7: Send the RFQ
    response = await client.post(
        f"/api/v1/procurement/rfqs/{rfq_id}/send",
        headers=auth_headers
    )
    assert response.status_code == 200
    sent_rfq = response.json()
    assert sent_rfq["status"] == "sent"

    # Step 8: Submit a Quote
    quote_data = {
        "supplier_id": supplier_id,
        "unit_price": 14.80,
        "lead_time_days": 4,
        "minimum_order_quantity": 100,
        "quote_valid_until": (date.today() + timedelta(days=30)).isoformat(),
        "notes": "Acme discount price for bulk order"
    }
    response = await client.post(
        f"/api/v1/procurement/rfqs/{rfq_id}/quotes",
        json=quote_data,
        headers=auth_headers
    )
    assert response.status_code == 201
    quote = response.json()
    quote_id = quote["id"]
    assert quote["status"] == "submitted"
    assert quote["supplier_name"] == "Acme Supplier Inc."
    print("QUOTE RESPONSE BODY:", quote)
    assert quote["rfq_id"] == rfq_id

    # Step 9: Compare Quotes
    response = await client.get(
        f"/api/v1/procurement/rfqs/{rfq_id}/quotes/compare?sort_by=price",
        headers=auth_headers
    )
    assert response.status_code == 200
    comparison = response.json()
    assert comparison["rfq"]["id"] == rfq_id
    assert len(comparison["quotes"]) == 1
    assert comparison["quotes"][0]["supplier_name"] == "Acme Supplier Inc."

    # Step 10: Award the RFQ
    award_data = {
        "quote_id": quote_id,
        "justification": "Acme bid had the lowest price and best lead time"
    }
    response = await client.post(
        f"/api/v1/procurement/rfqs/{rfq_id}/award",
        json=award_data,
        headers=auth_headers
    )
    assert response.status_code == 200
    award_result = response.json()
    assert award_result["rfq"]["id"] == rfq_id
    assert award_result["rfq"]["status"] == "awarded"
    assert award_result["purchase_order_id"] is not None

    # Step 11: Get RFQ detail and check Eager Loading Properties
    response = await client.get(
        f"/api/v1/procurement/rfqs/{rfq_id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    final_rfq = response.json()
    assert final_rfq["quotes_count"] == 2
    assert final_rfq["component_name"] == "Microcontroller chip ABC"
