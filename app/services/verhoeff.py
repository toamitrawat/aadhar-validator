"""
Verhoeff Algorithm Implementation for Aadhar Validation

The Verhoeff algorithm is a checksum formula for error detection developed by Jacobus Verhoeff.
It uses three lookup tables based on the dihedral group D5 to validate identification numbers.
"""

from typing import List


class VerhoeffValidator:
    """
    Implements the Verhoeff algorithm for validating checksums.

    This algorithm is used for validating 12-digit Indian Aadhar numbers.
    """

    # Multiplication table (dihedral group D5)
    MULTIPLICATION_TABLE = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
        [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
        [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
        [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
        [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
        [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
        [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
        [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
        [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]
    ]

    # Permutation table for position-based operations
    PERMUTATION_TABLE = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
        [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
        [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
        [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
        [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
        [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
        [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]
    ]

    # Inverse table
    INVERSE_TABLE = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]

    @classmethod
    def validate(cls, number: str) -> bool:
        """
        Validate a number using the Verhoeff algorithm.

        Args:
            number: String representation of the number to validate

        Returns:
            True if the number is valid according to Verhoeff algorithm, False otherwise
        """
        # Convert string to list of integers
        try:
            digits = [int(d) for d in str(number)]
        except ValueError:
            return False

        # Process digits from right to left
        checksum = 0
        for i, digit in enumerate(reversed(digits)):
            # Get the permuted digit based on position
            col = cls.PERMUTATION_TABLE[i % 8][digit]
            # Apply multiplication table operation
            checksum = cls.MULTIPLICATION_TABLE[checksum][col]

        # Valid if checksum is 0
        return checksum == 0

    @classmethod
    def generate_check_digit(cls, number: str) -> str:
        """
        Generate a check digit for a given number.

        This is useful for creating valid test Aadhar numbers.

        Args:
            number: String representation of the number (without check digit)

        Returns:
            The check digit as a string
        """
        # Convert string to list of integers
        digits = [int(d) for d in str(number)]

        # Process digits from right to left (starting at position 1 since position 0 will be the check digit)
        checksum = 0
        for i, digit in enumerate(reversed(digits), start=1):
            col = cls.PERMUTATION_TABLE[i % 8][digit]
            checksum = cls.MULTIPLICATION_TABLE[checksum][col]

        # Return the inverse of the checksum
        return str(cls.INVERSE_TABLE[checksum])

    @classmethod
    def generate_valid_number(cls, prefix: str) -> str:
        """
        Generate a complete valid number with check digit.

        Args:
            prefix: First 11 digits of the Aadhar number

        Returns:
            Complete 12-digit Aadhar number with valid check digit
        """
        if len(prefix) != 11:
            raise ValueError("Prefix must be exactly 11 digits")

        check_digit = cls.generate_check_digit(prefix)
        return prefix + check_digit
