from django import template
import os

register = template.Library()

@register.filter
def is_image(value):
    if not value:
        return False
    # use the name attribute of FieldFile
    filename = getattr(value, 'name', value)
    ext = os.path.splitext(filename)[1].lower()
    return ext in ('.png', '.jpg', '.jpeg', '.gif')

@register.filter
def is_video(value):
    if not value:
        return False
    filename = getattr(value, 'name', value)
    ext = os.path.splitext(filename)[1].lower()
    return ext in ('.mp4', '.mov', '.webm')
