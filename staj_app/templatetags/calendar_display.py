from django import template
from django.utils.translation import get_language

register = template.Library()
ARABIC = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


@register.filter
def calendar_digits(value):
    text = str(value)
    return text.translate(ARABIC) if get_language() == "ar" else text
