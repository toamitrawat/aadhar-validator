"""
Pytest configuration and fixtures for testing.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.verhoeff import VerhoeffValidator


@pytest.fixture
def client():
    """
    Create a FastAPI TestClient for testing API endpoints.

    Returns:
        TestClient instance
    """
    return TestClient(app)


@pytest.fixture
def valid_aadhar_numbers():
    """
    Generate valid Aadhar numbers for testing.

    Returns:
        List of valid 12-digit Aadhar numbers
    """
    # Generate some valid Aadhar numbers using the Verhoeff algorithm
    prefixes = [
        "12345678901",
        "23456789012",
        "34567890123",
        "98765432109",
        "11111111111",
        "99999999999",
        "55555555555",
        "12340000000",
    ]

    valid_numbers = []
    for prefix in prefixes:
        valid_number = VerhoeffValidator.generate_valid_number(prefix)
        valid_numbers.append(valid_number)

    return valid_numbers


@pytest.fixture
def invalid_aadhar_numbers():
    """
    Generate invalid Aadhar numbers for testing.

    Returns:
        List of invalid 12-digit Aadhar numbers
    """
    # These are 12 digits but have incorrect check digits
    return [
        "123456789012",  # Wrong check digit
        "123456789013",  # Wrong check digit
        "999999999999",  # All nines (unlikely to be valid)
        "000000000000",  # All zeros (unlikely to be valid)
        "111111111110",  # Wrong check digit
    ]


@pytest.fixture
def malformed_aadhar_numbers():
    """
    Generate malformed Aadhar numbers for testing validation errors.

    Returns:
        List of malformed inputs
    """
    return [
        "12345",           # Too short
        "12345678901234",  # Too long
        "12345678901a",    # Contains letters
        "1234-5678-901",   # Only 11 digits after cleaning
        "",                # Empty string
        "abcdefghijkl",    # All letters
        "123 456 789 0",   # Only 10 digits with spaces
    ]


@pytest.fixture
def generate_valid_aadhar():
    """
    Factory fixture to generate valid Aadhar numbers on demand.

    Returns:
        Function that generates a valid Aadhar number from a prefix
    """
    def _generate(prefix: str = None):
        if prefix is None:
            import random
            prefix = ''.join([str(random.randint(0, 9)) for _ in range(11)])
        return VerhoeffValidator.generate_valid_number(prefix)

    return _generate
