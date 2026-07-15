"""
Integration tests for Quality Control workflow
"""
import pytest
from datetime import datetime, timedelta
from httpx import AsyncClient
from app.models.quality import InspectionTypeEnum, InspectionResultEnum, DefectTypeEnum, SeverityEnum, ResponsiblePartyEnum, DefectStatusEnum


@pytest.mark.asyncio
async def test_complete_quality_workflow(
    client: AsyncClient,
    auth_headers: dict,
    db_session,
):
    # Step 1: Create a Component
    component_data = {
        "name": "Quality Test Resistor",
        "description": "Precision resistor for testing",
        "quantity": 1000,
        "cost": 0.15,
        "unit_of_measure": "pcs"
    }
    response = await client.post(
        "/api/inventory/components/",
        json=component_data,
        headers=auth_headers
    )
    assert response.status_code == 201
    component = response.json()
    component_id = component["id"]

    # Step 2: Create an Inspection Point
    inspection_point_data = {
        "inspection_type": "receiving",
        "name": "Incoming Resistor Check",
        "description": "Verify resistance value and package tolerance",
        "is_required": True,
        "checklist_items": [
            {"item": "Check resistance value", "type": "measurement", "required": True},
            {"item": "Check visual damage", "type": "pass_fail", "required": True}
        ]
    }
    response = await client.post(
        "/api/quality/inspections/points",
        json=inspection_point_data,
        headers=auth_headers
    )
    assert response.status_code == 201
    point = response.json()
    point_id = point["id"]
    assert point["name"] == "Incoming Resistor Check"
    assert point["inspection_type"] == "receiving"

    # Step 3: Record an Inspection Result
    # Get user id from token / db to act as inspector
    # Under test_engine setup, our user created in auth_headers fixture has ID 1.
    result_data = {
        "inspection_point_id": point_id,
        "inspector_id": 1,
        "component_id": component_id,
        "result": "pass",
        "checklist_results": [
            {"item": "Check resistance value", "result": "pass", "notes": "0.150k Ohm"},
            {"item": "Check visual damage", "result": "pass"}
        ],
        "measurements": {"resistance_kohm": 0.150},
        "notes": "All check items passed successfully."
    }
    response = await client.post(
        "/api/quality/inspections/results",
        json=result_data,
        headers=auth_headers
    )
    assert response.status_code == 201
    result = response.json()
    result_id = result["id"]
    assert result["result"] == "pass"

    # Step 4: List Inspection Results and verify Eager Loading Properties
    response = await client.get(
        "/api/quality/inspections/results",
        headers=auth_headers
    )
    assert response.status_code == 200
    results = response.json()
    assert len(results) >= 1
    matched_result = next(r for r in results if r["id"] == result_id)
    assert matched_result["inspection_point_name"] == "Incoming Resistor Check"
    assert matched_result["inspector_name"] == "testuser"

    # Step 5: Create a Defect Record
    defect_data = {
        "component_id": component_id,
        "inspection_result_id": result_id,
        "defect_type": "material",
        "defect_category": "Dimensional Out of Tolerance",
        "severity": "major",
        "description": "Visual scratches on the outer package and pins slightly bent",
        "location": "Pins 1 and 2",
        "quantity_affected": 5,
        "reported_by_id": 1,
        "responsible_party": "supplier"
    }
    response = await client.post(
        "/api/quality/defects/",
        json=defect_data,
        headers=auth_headers
    )
    assert response.status_code == 201
    defect = response.json()
    defect_id = defect["id"]
    assert defect["defect_type"] == "material"
    assert defect["severity"] == "major"
    assert defect["status"] == "open"

    # Step 6: List Defects and verify Eager Loading Properties
    response = await client.get(
        "/api/quality/defects/",
        headers=auth_headers
    )
    assert response.status_code == 200
    defects = response.json()
    assert len(defects) >= 1
    matched_defect = next(d for d in defects if d["id"] == defect_id)
    assert matched_defect["component_name"] == "Quality Test Resistor"
    assert matched_defect["reported_by_name"] == "testuser"

    # Step 7: Close the Defect
    response = await client.post(
        f"/api/quality/defects/{defect_id}/close",
        headers=auth_headers
    )
    assert response.status_code == 200
    closed_defect = response.json()
    assert closed_defect["status"] == "closed"
