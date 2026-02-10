"""
Example usage of the Aadhar Validation API.

This demonstrates how to use the API both directly (via the Verhoeff validator)
and through HTTP requests.
"""

import requests
from app.services.verhoeff import VerhoeffValidator


def direct_validation_example():
    """Example of using the Verhoeff validator directly."""
    print("=== Direct Validation Example ===\n")

    # Generate a valid Aadhar number
    prefix = "12345678901"
    valid_aadhar = VerhoeffValidator.generate_valid_number(prefix)
    print(f"Generated valid Aadhar: {valid_aadhar}")
    print(f"Is valid: {VerhoeffValidator.validate(valid_aadhar)}\n")

    # Test with an invalid Aadhar (modified last digit)
    invalid_aadhar = valid_aadhar[:-1] + str((int(valid_aadhar[-1]) + 1) % 10)
    print(f"Modified Aadhar: {invalid_aadhar}")
    print(f"Is valid: {VerhoeffValidator.validate(invalid_aadhar)}\n")


def api_validation_example():
    """Example of using the API via HTTP requests."""
    print("=== API Validation Example ===\n")

    base_url = "http://localhost:8000"

    # Generate a valid Aadhar number
    valid_aadhar = VerhoeffValidator.generate_valid_number("98765432109")

    try:
        # Test with valid Aadhar
        print(f"Testing valid Aadhar: {valid_aadhar}")
        response = requests.post(
            f"{base_url}/api/v1/validate",
            json={"aadhar_number": valid_aadhar}
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}\n")

        # Test with formatted Aadhar (spaces)
        formatted_aadhar = f"{valid_aadhar[:4]} {valid_aadhar[4:8]} {valid_aadhar[8:]}"
        print(f"Testing formatted Aadhar: {formatted_aadhar}")
        response = requests.post(
            f"{base_url}/api/v1/validate",
            json={"aadhar_number": formatted_aadhar}
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}\n")

        # Test with invalid Aadhar
        invalid_aadhar = valid_aadhar[:-1] + str((int(valid_aadhar[-1]) + 1) % 10)
        print(f"Testing invalid Aadhar: {invalid_aadhar}")
        response = requests.post(
            f"{base_url}/api/v1/validate",
            json={"aadhar_number": invalid_aadhar}
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}\n")

        # Test with malformed input
        print("Testing malformed Aadhar: 12345")
        response = requests.post(
            f"{base_url}/api/v1/validate",
            json={"aadhar_number": "12345"}
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}\n")

        # Test health endpoint
        print("Testing health endpoint")
        response = requests.get(f"{base_url}/api/v1/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}\n")

    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to API. Make sure the server is running.")
        print("Start the server with: python run.py")


if __name__ == "__main__":
    print("Aadhar Validation API - Usage Examples")
    print("=" * 50)
    print()

    # Direct validation example
    direct_validation_example()

    # API validation example (requires server to be running)
    print("\nNote: The following examples require the API server to be running.")
    print("Start the server with: python run.py\n")
    api_validation_example()
