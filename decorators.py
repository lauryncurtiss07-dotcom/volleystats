from functools import wraps

from exceptions import ValidationError


def non_empty_string(func):
    @wraps(func)
    def wrapper(value: str, *args, **kwargs):
        if not isinstance(value, str) or not value.strip():
            raise ValidationError("Input cannot be empty.")
        return func(value, *args, **kwargs)

    return wrapper
