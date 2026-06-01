import uuid
from datetime import datetime

from django.core.exceptions import ValidationError
from PIL import Image


def evidence_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    now = datetime.now()
    new_filename = f"{uuid.uuid4()}.{ext}"
    return f"evidence/{now.year}/{now.month:02d}/{new_filename}"

def validate_evidence_file(value):
    limit = 10 * 1024 * 1024
    if value.size > limit:
        raise ValidationError('File too large. Size should not exceed 10 MiB.')

    ext = value.name.split('.')[-1].lower()
    allowed_extensions = ['png', 'jpg', 'jpeg', 'webp', 'gif', 'pdf']
    if ext not in allowed_extensions:
        raise ValidationError(f"Unsupported file extension. Allowed extensions are: {', '.join(allowed_extensions)}")

def strip_exif(image_path):
    try:
        image = Image.open(image_path)

        # We only need to strip EXIF from formats that support it (like JPEG, TIFF, sometimes PNG/WebP)
        # Pillow will drop EXIF when getting data without it
        data = list(image.getdata())
        image_without_exif = Image.new(image.mode, image.size)
        image_without_exif.putdata(data)

        # Save back in original format
        if image.format:
            image_without_exif.save(image_path, format=image.format)
        else:
            image_without_exif.save(image_path)
    except Exception:
        # If it's a PDF or something that PIL can't open, or an error occurs, just pass
        pass
