from django import template


register = template.Library()


@register.filter
def attr(obj, name):
    return getattr(obj, name, '')


@register.filter
def display_attr(obj, name):
    display_method = getattr(obj, f'get_{name}_display', None)
    if callable(display_method):
        return display_method()

    value = getattr(obj, name, '')
    return value() if callable(value) else value


@register.filter
def column_label(value):
    return str(value).replace('_', ' ').title()
