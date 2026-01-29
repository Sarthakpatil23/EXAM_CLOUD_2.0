from django import template

register = template.Library()

@register.filter
def times(number):
    return range(number)

@register.filter
def to(value, arg):
    return range(value, arg + 1)

@register.filter
def get_item(dictionary, key):
    """Custom filter to get a value from a dictionary by key."""
    return dictionary.get(str(key), None)

@register.filter
def split(value, delimiter):
    """Split a string by delimiter and return a list."""
    if value:
        return value.split(delimiter)
    return []