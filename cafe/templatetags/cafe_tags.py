from django import template

register = template.Library()


@register.filter
def rupiah(value):
    try:
        return f"Rp {int(value):,.0f}".replace(",", ".")
    except (ValueError, TypeError):
        return value


@register.filter
def multiply(value, arg):
    try:
        return int(value) * int(arg)
    except (ValueError, TypeError):
        return 0
