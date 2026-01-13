"""Utilities for resolving contact names from phone numbers/emails."""
import sqlite3
import os
import re
import glob
from typing import Dict, Optional, Set, List, Tuple
from config import Config


class ContactResolver:
    """Resolve phone numbers/emails to contact names using macOS AddressBook database."""

    def __init__(self):
        """Initialize the contact resolver with a cache."""
        self._cache: Dict[str, str] = {}
        self._db_path = self._find_addressbook_db()
        self._phone_map = None  # Lazy load
        self._identifier_to_canonical: Dict[str, str] = {}  # Maps any identifier to canonical
        self._canonical_to_name: Dict[str, str] = {}  # Maps canonical identifier to name
        self._contact_aliases_loaded = False

    def _find_addressbook_db(self) -> Optional[str]:
        """
        Find the AddressBook database path.

        Returns:
            Path to the database with actual contact data
        """
        # Look for AddressBook databases in Sources directory (contains actual data)
        pattern = os.path.expanduser("~/Library/Application Support/AddressBook/Sources/*/AddressBook-v22.abcddb")
        db_files = glob.glob(pattern)

        if db_files:
            # Return the first one found (usually only one)
            return db_files[0]

        # Fallback to main database
        main_db = os.path.expanduser("~/Library/Application Support/AddressBook/AddressBook-v22.abcddb")
        if os.path.exists(main_db):
            return main_db

        return None

    def _load_phone_map(self) -> Dict[str, str]:
        """
        Load all phone numbers and names from AddressBook database.

        Returns:
            Dictionary mapping normalized phone numbers to contact names
        """
        if not self._db_path or not os.path.exists(self._db_path):
            return {}

        phone_map = {}

        try:
            conn = sqlite3.connect(f"file:{self._db_path}?immutable=1", uri=True)

            # Query to get all phone numbers with contact names
            query = """
            SELECT
                r.ZFIRSTNAME,
                r.ZLASTNAME,
                r.ZORGANIZATION,
                p.ZFULLNUMBER
            FROM ZABCDRECORD r
            JOIN ZABCDPHONENUMBER p ON p.ZOWNER = r.Z_PK
            WHERE p.ZFULLNUMBER IS NOT NULL
            """

            cursor = conn.execute(query)

            for row in cursor:
                first_name = row[0] or ""
                last_name = row[1] or ""
                organization = row[2] or ""
                phone_number = row[3]

                # Construct full name
                if first_name and last_name:
                    name = f"{first_name} {last_name}"
                elif first_name:
                    name = first_name
                elif last_name:
                    name = last_name
                elif organization:
                    name = organization
                else:
                    continue  # Skip if no name available

                # Normalize phone number (remove all non-digits)
                normalized = self._normalize_phone(phone_number)

                # Store multiple formats for better matching
                phone_map[normalized] = name
                phone_map[phone_number] = name  # Store original too

                # Store with +1 prefix if it's a 10-digit US number
                if len(normalized) == 10:
                    phone_map[f"+1{normalized}"] = name
                    phone_map[f"1{normalized}"] = name

            conn.close()

        except Exception as e:
            # If database query fails, return empty map
            pass

        return phone_map

    def _load_contact_aliases(self):
        """
        Load all contact aliases (phones + emails) and build canonical identifier mapping.

        This allows consolidating multiple identifiers (phone, email, work phone)
        that belong to the same contact.
        """
        if self._contact_aliases_loaded or not self._db_path:
            return

        try:
            conn = sqlite3.connect(f"file:{self._db_path}?immutable=1", uri=True)

            # Get all phones and emails for each contact
            query = """
            SELECT
                r.Z_PK as contact_id,
                r.ZFIRSTNAME,
                r.ZLASTNAME,
                r.ZORGANIZATION,
                p.ZFULLNUMBER as phone,
                e.ZADDRESS as email
            FROM ZABCDRECORD r
            LEFT JOIN ZABCDPHONENUMBER p ON p.ZOWNER = r.Z_PK
            LEFT JOIN ZABCDEMAILADDRESS e ON e.ZOWNER = r.Z_PK
            WHERE p.ZFULLNUMBER IS NOT NULL OR e.ZADDRESS IS NOT NULL
            """

            cursor = conn.execute(query)

            # Group identifiers by contact_id
            contact_identifiers: Dict[int, Set[str]] = {}
            contact_names: Dict[int, str] = {}

            for row in cursor:
                contact_id = row[0]
                first_name = row[1] or ""
                last_name = row[2] or ""
                organization = row[3] or ""
                phone = row[4]
                email = row[5]

                # Build name
                if first_name and last_name:
                    name = f"{first_name} {last_name}"
                elif first_name:
                    name = first_name
                elif last_name:
                    name = last_name
                elif organization:
                    name = organization
                else:
                    name = None

                if name:
                    contact_names[contact_id] = name

                if contact_id not in contact_identifiers:
                    contact_identifiers[contact_id] = set()

                # Add phone variants
                if phone:
                    contact_identifiers[contact_id].add(phone)
                    normalized = self._normalize_phone(phone)
                    contact_identifiers[contact_id].add(normalized)
                    if len(normalized) == 10:
                        contact_identifiers[contact_id].add(f"+1{normalized}")
                        contact_identifiers[contact_id].add(f"1{normalized}")
                    elif len(normalized) == 11 and normalized.startswith('1'):
                        contact_identifiers[contact_id].add(f"+{normalized}")

                # Add email
                if email:
                    contact_identifiers[contact_id].add(email.lower())
                    contact_identifiers[contact_id].add(email)

            conn.close()

            # Build the canonical mapping
            # Use the first phone number as canonical, or first email if no phone
            for contact_id, identifiers in contact_identifiers.items():
                if contact_id not in contact_names:
                    continue

                name = contact_names[contact_id]

                # Find canonical identifier (prefer phone with +1 prefix)
                canonical = None
                for ident in identifiers:
                    if ident.startswith('+1') and len(ident) == 12:
                        canonical = ident
                        break
                if not canonical:
                    for ident in identifiers:
                        if ident.startswith('+'):
                            canonical = ident
                            break
                if not canonical:
                    canonical = list(identifiers)[0]

                # Map all identifiers to this canonical
                self._canonical_to_name[canonical] = name
                for ident in identifiers:
                    self._identifier_to_canonical[ident] = canonical

            self._contact_aliases_loaded = True

        except Exception as e:
            pass

    def get_canonical_identifier(self, identifier: str) -> str:
        """
        Get the canonical identifier for a contact.

        This consolidates multiple identifiers (phone, email, work phone)
        that belong to the same person into a single canonical identifier.

        Args:
            identifier: Phone number or email

        Returns:
            Canonical identifier for this contact, or original if not found
        """
        if not Config.RESOLVE_CONTACT_NAMES:
            return identifier

        self._load_contact_aliases()

        # Try exact match
        if identifier in self._identifier_to_canonical:
            return self._identifier_to_canonical[identifier]

        # Try normalized phone
        normalized = self._normalize_phone(identifier)
        if normalized in self._identifier_to_canonical:
            return self._identifier_to_canonical[normalized]

        # Try with +1 prefix
        if len(normalized) == 10:
            with_prefix = f"+1{normalized}"
            if with_prefix in self._identifier_to_canonical:
                return self._identifier_to_canonical[with_prefix]

        # Try lowercase email
        if '@' in identifier:
            lower = identifier.lower()
            if lower in self._identifier_to_canonical:
                return self._identifier_to_canonical[lower]

        return identifier

    def get_contact_name(self, identifier: str) -> str:
        """
        Get the contact name for a phone number or email.

        Args:
            identifier: Phone number (e.g., +12015090888) or email address

        Returns:
            Contact name if found, otherwise the original identifier
        """
        # Check cache first
        if identifier in self._cache:
            return self._cache[identifier]

        # Only try to resolve if enabled in config
        if not Config.RESOLVE_CONTACT_NAMES:
            self._cache[identifier] = identifier
            return identifier

        # Lazy load phone map on first access
        if self._phone_map is None:
            self._phone_map = self._load_phone_map()

        # Try to find in phone map
        name = self._lookup_in_map(identifier)

        # Cache the result
        self._cache[identifier] = name
        return name

    def _lookup_in_map(self, identifier: str) -> str:
        """
        Look up identifier in the pre-loaded phone map.

        Args:
            identifier: Phone number or email

        Returns:
            Contact name if found, otherwise the identifier
        """
        if not self._phone_map:
            return identifier

        # Try exact match first
        if identifier in self._phone_map:
            return self._phone_map[identifier]

        # Try normalized version
        normalized = self._normalize_phone(identifier)
        if normalized in self._phone_map:
            return self._phone_map[normalized]

        # Try with +1 prefix
        if len(normalized) == 10:
            with_prefix = f"+1{normalized}"
            if with_prefix in self._phone_map:
                return self._phone_map[with_prefix]

        # Try without country code
        if len(normalized) == 11 and normalized.startswith('1'):
            without_prefix = normalized[1:]
            if without_prefix in self._phone_map:
                return self._phone_map[without_prefix]

        # No match found
        return identifier

    def _normalize_phone(self, identifier: str) -> str:
        """
        Normalize phone number for searching.

        Args:
            identifier: Raw phone number or email

        Returns:
            Normalized phone number (just digits)
        """
        # Remove all non-digit characters
        cleaned = re.sub(r'\D', '', identifier)
        return cleaned

    def format_identifier(self, identifier: str) -> str:
        """
        Format phone number or email for display.

        Args:
            identifier: Phone number or email

        Returns:
            Nicely formatted identifier
        """
        # Try to format US phone numbers
        cleaned = re.sub(r'[^\d]', '', identifier)

        if len(cleaned) == 11 and cleaned.startswith('1'):
            # US number: 1AAABBBCCCC -> (AAA) BBB-CCCC
            return f"({cleaned[1:4]}) {cleaned[4:7]}-{cleaned[7:11]}"
        elif len(cleaned) == 10:
            # US number without country code
            return f"({cleaned[0:3]}) {cleaned[3:6]}-{cleaned[6:10]}"

        # Return as-is for other formats
        return identifier


# Global instance for easy access
_resolver = ContactResolver()


def get_contact_name(identifier: str) -> str:
    """
    Get contact name for a phone number or email (convenience function).

    Args:
        identifier: Phone number or email

    Returns:
        Contact name if found, otherwise formatted identifier
    """
    return _resolver.get_contact_name(identifier)


def format_contact_display(identifier: str) -> str:
    """
    Get the best display name for a contact.

    Returns the contact name if found, otherwise a formatted phone number.

    Args:
        identifier: Phone number or email

    Returns:
        Best display name
    """
    name = _resolver.get_contact_name(identifier)

    # If we got a name (different from identifier), return it
    if name != identifier:
        return name

    # Otherwise, format the identifier nicely
    return _resolver.format_identifier(identifier)


def get_canonical_identifier(identifier: str) -> str:
    """
    Get the canonical identifier for a contact (convenience function).

    This consolidates multiple identifiers (phone, email, work phone)
    that belong to the same person into a single canonical identifier.

    Args:
        identifier: Phone number or email

    Returns:
        Canonical identifier for this contact
    """
    return _resolver.get_canonical_identifier(identifier)


def is_saved_contact(identifier: str) -> bool:
    """
    Check if a contact is saved in the address book.

    Args:
        identifier: Phone number or email

    Returns:
        True if the contact has a name in the address book, False otherwise
    """
    name = _resolver.get_contact_name(identifier)
    # If the name is different from the identifier, the contact is saved
    return name != identifier
