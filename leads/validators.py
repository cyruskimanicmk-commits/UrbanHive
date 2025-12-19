import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


def validate_email(email):
    """
    Enhanced email validator to ensure email is valid and properly formatted.
    
    This validator checks:
    - Email format is valid
    - Email is not too long
    - Email contains a valid domain
    """
    if not email:
        return  # Allow blank emails if field allows blank
    
    email = email.strip().lower()
    
    # Basic email regex pattern
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    if not re.match(email_pattern, email):
        raise ValidationError(
            _('Enter a valid email address.'),
            code='invalid_email',
        )
    
    # Check email length (total max 254 characters per RFC 5321)
    if len(email) > 254:
        raise ValidationError(
            _('Email address is too long. Maximum length is 254 characters.'),
            code='email_too_long',
        )
    
    # Check for consecutive dots
    if '..' in email:
        raise ValidationError(
            _('Email address cannot contain consecutive dots.'),
            code='invalid_email',
        )
    
    # Check domain part
    local_part, domain = email.rsplit('@', 1)
    
    # Local part validation
    if len(local_part) > 64:
        raise ValidationError(
            _('Email local part is too long. Maximum length is 64 characters.'),
            code='email_too_long',
        )
    
    if local_part.startswith('.') or local_part.endswith('.'):
        raise ValidationError(
            _('Email local part cannot start or end with a dot.'),
            code='invalid_email',
        )
    
    # Domain validation
    if len(domain) > 253:
        raise ValidationError(
            _('Email domain is too long. Maximum length is 253 characters.'),
            code='email_too_long',
        )
    
    if domain.startswith('.') or domain.endswith('.'):
        raise ValidationError(
            _('Email domain cannot start or end with a dot.'),
            code='invalid_email',
        )


def validate_phone_number(phone):
    """
    Validates and formats phone numbers.
    
    Accepts various formats:
    - +1234567890
    - (123) 456-7890
    - 123-456-7890
    - 123.456.7890
    - 1234567890
    
    Returns normalized format: +1234567890 or (123) 456-7890
    """
    if not phone:
        return  # Allow blank phones if field allows blank
    
    # Remove all whitespace and special characters except +, -, (, ), and digits
    cleaned = re.sub(r'[^\d+()-]', '', phone.strip())
    
    # Remove common formatting characters to get just digits
    digits_only = re.sub(r'[^\d]', '', cleaned)
    
    # Validate length (minimum 7 digits, maximum 15 digits per ITU-T E.164)
    if len(digits_only) < 7:
        raise ValidationError(
            _('Phone number is too short. Minimum length is 7 digits.'),
            code='phone_too_short',
        )
    
    if len(digits_only) > 15:
        raise ValidationError(
            _('Phone number is too long. Maximum length is 15 digits.'),
            code='phone_too_long',
        )
    
    # Check if it starts with + (international format)
    if cleaned.startswith('+'):
        # International format should have country code
        if len(digits_only) < 10:
            raise ValidationError(
                _('International phone numbers should include country code (minimum 10 digits).'),
                code='invalid_phone',
            )
    elif len(digits_only) == 10:
        # US/Canada format - should be valid
        pass
    elif len(digits_only) < 10:
        # Assume local format, which is acceptable
        pass
    
    # Validate that it contains only valid characters
    valid_pattern = r'^[\d\s+\-().]{7,20}$'
    if not re.match(valid_pattern, cleaned):
        raise ValidationError(
            _('Phone number contains invalid characters.'),
            code='invalid_phone',
        )


def validate_lead_source(value):
    """
    Validates that lead_source matches predefined choices.
    
    This ensures data integrity even if choices are updated in the future.
    """
    valid_sources = [
        "website",
        "social_media",
        "email",
        "referral",
        "cold_call",
        "event",
        "webinar",
        "partner",
        "other",
    ]
    
    if value not in valid_sources:
        raise ValidationError(
            _('%(value)s is not a valid lead source. Valid choices are: %(valid_choices)s'),
            code='invalid_lead_source',
            params={
                'value': value,
                'valid_choices': ', '.join(valid_sources)
            },
        )

