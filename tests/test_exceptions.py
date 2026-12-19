"""
PHASE F - STEP 14
CONTROLLED EXCEPTION TESTING (E01-E06)

Online Support Ticket Management System

E01 - Database failure during ticket creation
E02 - Database failure during ticket retrieval
E03 - Unexpected exception during ticket update
E04 - Unexpected exception during ticket deletion
E05 - Mocked dependency raises an exception
E06 - Database session or dependency failure

All failures are simulated using MagicMock.
The real database is not corrupted.
"""

import logging
from datetime import datetime
from unittest.mock import MagicMock

from sqlalchemy.exc import SQLAlchemyError

import crud
from database import get_db
from main import app
from logging_config import logger


# ============================================================
# EXPECTED SAFE ERROR RESPONSE
# ============================================================

SAFE_ERROR = {
    "detail": "An unexpected error occurred"
}


# ============================================================
# SCENARIO DESCRIPTIONS
# ============================================================

EXCEPTION_DESCRIPTIONS = {
    "E01": "Database failure during ticket creation",
    "E02": "Database failure during ticket retrieval",
    "E03": "Unexpected exception during ticket update",
    "E04": "Unexpected exception during ticket deletion",
    "E05": "Mocked dependency raises an exception",
    "E06": "Database session or dependency failure"
}


# ============================================================
# COMMON VERIFICATION AND TERMINAL OUTPUT
# ============================================================

def assert_safe_failure(response, caplog, scenario_id):
    """
    Verify:
    1. HTTP 500 response
    2. Safe JSON response
    3. ERROR-level application log
    4. No internal exception details exposed

    Display actual execution evidence in the terminal.
    """

    # Verify HTTP status
    assert response.status_code == 500, (
        "Expected HTTP 500, received {}".format(
            response.status_code
        )
    )

    # Verify response body
    assert response.json() == SAFE_ERROR, (
        "Unexpected response: {}".format(response.json())
    )

    # Collect actual ERROR logs
    error_records = [
        record
        for record in caplog.records
        if record.levelno == logging.ERROR
        and record.name == logger.name
    ]

    assert error_records, (
        "Expected an ERROR-level application log entry"
    )

    # Verify internal exception details are hidden
    assert "controlled-private-detail" not in response.text

    # Display results
    print("\n" + "=" * 65)
    print(
        "{} - {}".format(
            scenario_id,
            EXCEPTION_DESCRIPTIONS[scenario_id]
        )
    )
    print("=" * 65)

    print("HTTP Status:", response.status_code)
    print("Response Body:", response.json())

    print("\nActual ERROR logs:")

    for record in error_records:
        timestamp = datetime.fromtimestamp(
            record.created
        ).strftime("%Y-%m-%d %H:%M:%S")

        print(
            "{} | {} | {} | {}".format(
                timestamp,
                record.levelname,
                record.name,
                record.getMessage()
            )
        )

    print("\nHTTP 500 verification: PASSED")
    print("Safe response verification: PASSED")
    print("ERROR logging verification: PASSED")
    print("Sensitive information protection: PASSED")

    print("=" * 65)


# ============================================================
# E01 - DATABASE FAILURE DURING TICKET CREATION
# ============================================================

def test_E01_database_failure_during_ticket_creation(
    logged_in,
    ticket_data,
    monkeypatch,
    caplog
):

    mock = MagicMock(
        side_effect=SQLAlchemyError(
            "controlled-private-detail"
        )
    )

    monkeypatch.setattr(
        crud,
        "create_ticket",
        mock
    )

    with caplog.at_level(logging.ERROR, logger=logger.name):
        response = logged_in.post(
            "/tickets",
            json=ticket_data
        )

    assert_safe_failure(response, caplog, "E01")

    mock.assert_called_once()

    print("E01 PASSED - Database failure during ticket creation")


# ============================================================
# E02 - DATABASE FAILURE DURING TICKET RETRIEVAL
# ============================================================

def test_E02_database_failure_during_ticket_retrieval(
    logged_in,
    monkeypatch,
    caplog
):

    mock = MagicMock(
        side_effect=SQLAlchemyError(
            "controlled-private-detail"
        )
    )

    monkeypatch.setattr(
        crud,
        "get_ticket",
        mock
    )

    with caplog.at_level(logging.ERROR, logger=logger.name):
        response = logged_in.get("/tickets/1")

    assert_safe_failure(response, caplog, "E02")

    mock.assert_called_once()

    print("E02 PASSED - Database failure during ticket retrieval")


# ============================================================
# E03 - UNEXPECTED EXCEPTION DURING TICKET UPDATE
# ============================================================

def test_E03_unexpected_exception_during_ticket_update(
    logged_in,
    ticket_data,
    monkeypatch,
    caplog
):

    # Create a valid ticket
    create_response = logged_in.post(
        "/tickets",
        json=ticket_data
    )

    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    # Simulate unexpected exception
    mock = MagicMock(
        side_effect=RuntimeError(
            "controlled-private-detail"
        )
    )

    monkeypatch.setattr(
        crud,
        "update_ticket",
        mock
    )

    with caplog.at_level(logging.ERROR, logger=logger.name):
        response = logged_in.put(
            "/tickets/{}".format(ticket_id),
            json=ticket_data
        )

    assert_safe_failure(response, caplog, "E03")

    mock.assert_called_once()

    print("E03 PASSED - Unexpected exception during ticket update")


# ============================================================
# E04 - UNEXPECTED EXCEPTION DURING TICKET DELETION
# ============================================================

def test_E04_unexpected_exception_during_ticket_deletion(
    logged_in,
    ticket_data,
    monkeypatch,
    caplog
):

    # Create a valid ticket
    create_response = logged_in.post(
        "/tickets",
        json=ticket_data
    )

    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    # Simulate unexpected exception
    mock = MagicMock(
        side_effect=RuntimeError(
            "controlled-private-detail"
        )
    )

    monkeypatch.setattr(
        crud,
        "delete_ticket",
        mock
    )

    with caplog.at_level(logging.ERROR, logger=logger.name):
        response = logged_in.delete(
            "/tickets/{}".format(ticket_id)
        )

    assert_safe_failure(response, caplog, "E04")

    mock.assert_called_once()

    print("E04 PASSED - Unexpected exception during ticket deletion")


# ============================================================
# E05 - MOCKED DEPENDENCY RAISES AN EXCEPTION
# ============================================================

def test_E05_mocked_dependency_raises_an_exception(
    logged_in,
    monkeypatch,
    caplog
):

    mock = MagicMock(
        side_effect=RuntimeError(
            "controlled-private-detail"
        )
    )

    monkeypatch.setattr(
        crud,
        "get_ticket",
        mock
    )

    with caplog.at_level(logging.ERROR, logger=logger.name):
        response = logged_in.get("/tickets/5")

    assert_safe_failure(response, caplog, "E05")

    mock.assert_called_once()

    print("E05 PASSED - Mocked dependency raises an exception")


# ============================================================
# E06 - DATABASE SESSION OR DEPENDENCY FAILURE
# ============================================================

def test_E06_database_session_or_dependency_failure(
    client,
    caplog
):

    mock = MagicMock(
        side_effect=SQLAlchemyError(
            "controlled-private-detail"
        )
    )

    # Replace database dependency
    def broken_db():
        yield mock()

    app.dependency_overrides[get_db] = broken_db

    try:
        with caplog.at_level(logging.ERROR, logger=logger.name):
            response = client.post(
                "/register",
                json={
                    "name": "Exception Test",
                    "email": "exception@example.com",
                    "password": "Support@123"
                }
            )

        assert_safe_failure(response, caplog, "E06")

        mock.assert_called_once()

        print("E06 PASSED - Database session or dependency failure")

    finally:
        # Restore the original dependency
        app.dependency_overrides.pop(get_db, None)