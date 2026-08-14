import os
from datetime import date
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.utils import timezone

# --- Regex Patterns ---
PHONE_REGEX = RegexValidator(
    regex=r'^\+?1?\d{9,15}$',
    message="Phone number must be entered in international format: '+256700000000' or '0700000000'. Up to 15 digits allowed."
)

NAME_REGEX = RegexValidator(
    regex=r"^[a-zA-Z\s'-]{2,50}$",
    message="Names must contain only letters, spaces, hyphens, and apostrophes (2-50 characters)."
)

NATIONAL_ID_REGEX = RegexValidator(
    regex=r'^[A-Z0-9]{8,20}$',
    message="National ID / NIN must be 8-20 uppercase alphanumeric characters."
)

COURSE_CODE_REGEX = RegexValidator(
    regex=r'^[A-Z]{2,10}$',
    message="Course code must be 2 to 10 uppercase letters (e.g., CSC, BIT, BBA)."
)

INTAKE_MONTH_REGEX = RegexValidator(
    regex=r'^(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)$',
    message="Intake month must be a valid 3-letter abbreviation (e.g., JAN, AUG)."
)

# --- Dynamic Field Validators ---
def validate_file_size_5mb(file_obj):
    """Enforces maximum file size limit of 5MB for academic documents."""
    max_size_bytes = 5 * 1024 * 1024  # 5MB
    if file_obj.size > max_size_bytes:
        raise ValidationError(f"File size exceeds maximum limit of 5MB. Uploaded size: {file_obj.size / (1024 * 1024):.2f}MB.")

def validate_image_file_2mb(file_obj):
    """Enforces maximum file size limit of 2MB and valid image extension for passport photos."""
    max_size_bytes = 2 * 1024 * 1024  # 2MB
    ext = os.path.splitext(file_obj.name)[1].lower()
    valid_extensions = ['.jpg', '.jpeg', '.png']
    
    if ext not in valid_extensions:
        raise ValidationError(f"Unsupported image format '{ext}'. Allowed formats: .jpg, .jpeg, .png.")
    if file_obj.size > max_size_bytes:
        raise ValidationError(f"Image size exceeds maximum limit of 2MB. Uploaded size: {file_obj.size / (1024 * 1024):.2f}MB.")

def validate_date_of_birth(value):
    """Ensures student is at least 14 years old and DOB is not in the future."""
    today = date.today()
    if value > today:
        raise ValidationError("Date of birth cannot be in the future.")
    
    age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
    if age < 14:
        raise ValidationError(f"Student must be at least 14 years old. Calculated age: {age}.")
    if age > 80:
        raise ValidationError("Please verify the date of birth. Entered age exceeds 80 years.")

def validate_admission_date(value):
    """Ensures admission date is reasonable (not prior to 2000 and not beyond 1 year in the future)."""
    today = date.today()
    if value.year < 2000:
        raise ValidationError("Admission date cannot be earlier than the year 2000.")
    if value.year > today.year + 1:
        raise ValidationError("Admission date cannot be set more than 1 year into the future.")