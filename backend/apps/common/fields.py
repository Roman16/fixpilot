from rest_framework import serializers


class IdField(serializers.Field):
    """Input: a string or int id. Output: always a string."""

    default_error_messages = {"invalid": "Некоректний ідентифікатор."}

    def to_internal_value(self, data):
        if isinstance(data, bool):
            self.fail("invalid")
        if isinstance(data, int):
            return data
        if isinstance(data, str) and data.strip().isdigit():
            return int(data.strip())
        self.fail("invalid")

    def to_representation(self, value):
        return str(value)


def sid(value):
    """Id (or None) -> string (or None) for API output."""
    return None if value is None else str(value)
