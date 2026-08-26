import os
from datetime import date
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError

# --- Regex Validators ---

PHONE_REGEX = RegexValidator(
    regex=r"^(?:\+256|0)[701234789]\d{8}$",
    message="Enter a valid Ugandan phone number (e.g., +256700000000 or 0700000000)."
)

NATIONAL_ID_REGEX = RegexValidator(
    regex=r"^[A-PR-WYZA-PR-W0-9]{8,20}$",
    message="Enter a valid National ID (NIN) or Passport number (8 to 20 alphanumeric characters)."
)

NAME_REGEX = RegexValidator(
    regex=r"^[A-Za-z\s'-]{2,50}$",
    message="Names must contain only letters, spaces, hyphens, or apostrophes (2-50 characters)."
)

# Optional / Legacy Regexes (retained to prevent import errors in legacy tools)
COURSE_CODE_REGEX = RegexValidator(
    regex=r"^[A-Z0-9]{2,10}$",
    message="Course code must be 2-10 uppercase alphanumeric characters."
)

INTAKE_MONTH_REGEX = RegexValidator(
    regex=r"^(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)$",
    message="Intake month must be a valid 3-letter month abbreviation."
)


# --- File Upload Validators ---

def validate_image_file_2mb(file_obj):
    """Validates passport photos (max 2MB, image extensions only)."""
    max_size = 2 * 1024 * 1024  # 2MB
    if file_obj.size > max_size:
        raise ValidationError("Image file size must not exceed 2MB.")

    ext = os.path.splitext(file_obj.name)[1].lower()
    valid_extensions = ['.jpg', '.jpeg', '.png']
    if ext not in valid_extensions:
        raise ValidationError("Unsupported image format. Allowed formats: .jpg, .jpeg, .png")


def validate_file_size_5mb(file_obj):
    """Validates academic documents (max 5MB)."""
    max_size = 5 * 1024 * 1024  # 5MB
    if file_obj.size > max_size:
        raise ValidationError("Document file size must not exceed 5MB.")


# --- Date Validators ---

def validate_date_of_birth(value):
    """Ensures student is at least 14 years old and DOB is in the past."""
    if not value:
        return
    today = date.today()
    if value >= today:
        raise ValidationError("Date of birth cannot be in the future.")

    age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
    if age < 14:
        raise ValidationError("Student must be at least 14 years old.")


def validate_admission_date(value):
    """Ensures admission date is not in the future beyond 1 year."""
    if not value:
        return
    today = date.today()
    if value.year > today.year + 1:
        raise ValidationError("Admission date cannot be set more than 1 year in advance.")