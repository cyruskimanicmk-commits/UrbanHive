# A/B Testing Setup Guide

This guide explains how to use the A/B testing system to create and manage tests, assign variants to users, and track conversions.

## Overview

The A/B testing system provides:
- **Test Management**: Create and configure A/B tests
- **Automatic Assignment**: Middleware automatically assigns variants to users
- **Consistent Assignment**: Same user/session always gets the same variant
- **Conversion Tracking**: Track conversions and calculate statistics
- **Admin Interface**: Manage tests and view statistics

## Features

- **Traffic Split**: Configurable percentage split (e.g., 50/50, 80/20)
- **Consistent Hashing**: Users always get the same variant
- **Anonymous Support**: Works with anonymous users via session ID
- **Conversion Goals**: Define custom conversion goals per test
- **Test Periods**: Set start and end dates for tests
- **Real-time Statistics**: View conversion rates and test performance

## Models

### ABTest

Main model for A/B test configuration.

**Fields:**
- `name`: Unique test name
- `variant_a_name`: Name of control variant (default: "Control")
- `variant_b_name`: Name of test variant (default: "Variant")
- `traffic_split`: Percentage for variant B (0-100, default: 50)
- `conversion_goal`: Conversion goal identifier (e.g., "button_click")
- `status`: Test status (draft, active, paused, completed)
- `start_date`: Optional start date
- `end_date`: Optional end date

### UserVariantAssignment

Tracks which variant each user/session was assigned.

**Fields:**
- `test`: Reference to ABTest
- `user`: User instance (null for anonymous)
- `session_id`: Session ID for anonymous users
- `variant`: Assigned variant ('A' or 'B')
- `conversion_count`: Number of conversions
- `last_conversion_at`: Timestamp of last conversion

## Setup

### 1. Middleware Configuration

Middleware is already configured in `settings.py`:

```python
MIDDLEWARE = [
    # ... other middleware
    "ab_testing.middleware.ABTestingMiddleware",
    "ab_testing.middleware.ABTestingVaryMiddleware",
    # ... rest of middleware
]
```

### 2. Create A/B Test

Via Django Admin or code:

```python
from ab_testing.models import ABTest

test = ABTest.objects.create(
    name="homepage_cta",
    description="Test different CTA button colors",
    status="active",
    variant_a_name="Blue Button",
    variant_b_name="Green Button",
    traffic_split=50,  # 50% to variant B
    conversion_goal="cta_button_click",
)
```

## Usage

### In Django Templates

```django
{% if request.ab_variants.homepage_cta == 'A' %}
    {# Control variant #}
    <button style="background: blue;">Click Here</button>
{% elif request.ab_variants.homepage_cta == 'B' %}
    {# Test variant #}
    <button style="background: green;">Get Started!</button>
{% endif %}
```

### In Django Views

```python
def my_view(request):
    variant = request.ab_variants.get('homepage_cta', 'A')
    
    if variant == 'A':
        template_name = 'control_template.html'
    else:
        template_name = 'variant_template.html'
    
    return render(request, template_name)
```

### Get Variant Programmatically

```python
from ab_testing.utils import get_variant_for_test

# For authenticated users
variant = get_variant_for_test('homepage_cta', user=request.user)

# For anonymous users
variant = get_variant_for_test('homepage_cta', session_id=request.session.session_key)
```

### Record Conversion

```python
from ab_testing.utils import record_conversion

# Record conversion
record_conversion(
    'homepage_cta',
    user=request.user if request.user.is_authenticated else None,
    session_id=request.session.session_key,
)
```

### Via API

```javascript
// Record conversion via API
fetch('/api/ab-testing/convert/', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrfToken,
    },
    body: JSON.stringify({
        test_name: 'homepage_cta'
    })
});
```

### Get Statistics

```python
from ab_testing.utils import get_test_statistics

stats = get_test_statistics('homepage_cta')

print(f"Variant A conversion rate: {stats['variant_a']['conversion_rate']}%")
print(f"Variant B conversion rate: {stats['variant_b']['conversion_rate']}%")
print(f"Improvement: {stats['improvement']}%")
```

## How It Works

### 1. User Requests Page

When a user makes a request:
1. Middleware checks for active A/B tests
2. Looks up or creates variant assignment
3. Uses consistent hashing to ensure same variant
4. Adds variant info to `request.ab_tests` and `request.ab_variants`

### 2. Consistent Assignment

- Uses MD5 hash of `test_id + user_id` or `test_id + session_id`
- Same user/session always gets the same variant
- Traffic split is respected across all users

### 3. Conversion Tracking

When conversion occurs:
1. Call `record_conversion()` or use API endpoint
2. System finds assignment for user/session
3. Increments conversion count
4. Updates last conversion timestamp

## Examples

### Example 1: CTA Button Test

```python
# Create test
test = ABTest.objects.create(
    name="cta_button_test",
    variant_a_name="Blue Button",
    variant_b_name="Green Button",
    traffic_split=50,
    conversion_goal="button_click",
    status="active",
)
```

Template:
```django
{% if request.ab_variants.cta_button_test == 'A' %}
    <button class="btn-blue">Click Here</button>
{% else %}
    <button class="btn-green">Get Started!</button>
{% endif %}

<script>
document.querySelector('button').addEventListener('click', function() {
    fetch('/api/ab-testing/convert/', {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-CSRFToken': '{{ csrf_token }}'},
        body: JSON.stringify({test_name: 'cta_button_test'})
    });
});
</script>
```

### Example 2: Headline Test

```python
test = ABTest.objects.create(
    name="homepage_headline",
    variant_a_name="Short Headline",
    variant_b_name="Long Headline",
    traffic_split=30,  # 30% to variant B
    conversion_goal="form_submit",
    status="active",
)
```

Template:
```django
{% if request.ab_variants.homepage_headline == 'A' %}
    <h1>Welcome</h1>
{% else %}
    <h1>Welcome! Start Your Journey Today and Transform Your Business</h1>
{% endif %}
```

### Example 3: Pricing Page Test

```python
test = ABTest.objects.create(
    name="pricing_page",
    variant_a_name="Two Columns",
    variant_b_name="Three Columns",
    traffic_split=50,
    conversion_goal="purchase",
    status="active",
    start_date=timezone.now(),
    end_date=timezone.now() + timedelta(days=30),
)
```

## Admin Interface

### View Tests

Navigate to Django Admin > A/B Testing > A/B Tests

Features:
- List all tests with status and statistics
- Filter by status, date
- Search by name, description
- View detailed statistics

### View Assignments

Navigate to Django Admin > A/B Testing > User Variant Assignments

Features:
- See all user assignments
- Filter by test, variant
- View conversion counts
- Track user journey

## API Endpoints

### Record Conversion

**POST** `/api/ab-testing/convert/`

Body:
```json
{
  "test_name": "homepage_cta"
}
```

Response:
```json
{
  "success": true,
  "message": "Conversion recorded"
}
```

### Get Statistics

**GET** `/api/ab-testing/statistics/<test_name>/`

Requires authentication.

Response:
```json
{
  "test_name": "homepage_cta",
  "status": "active",
  "total_assignments": 1000,
  "variant_a": {
    "name": "Blue Button",
    "assignments": 500,
    "conversions": 50,
    "conversion_rate": 10.0
  },
  "variant_b": {
    "name": "Green Button",
    "assignments": 500,
    "conversions": 75,
    "conversion_rate": 15.0
  },
  "improvement": 5.0
}
```

## Best Practices

### 1. Test Naming

Use descriptive, unique names:
- `homepage_cta_button`
- `pricing_page_layout`
- `signup_form_fields`

### 2. Conversion Goals

Use consistent naming:
- `button_click`
- `form_submit`
- `purchase_complete`
- `signup_complete`

### 3. Traffic Split

- Start with 50/50 for equal comparison
- Use 80/20 for testing new features cautiously
- Use 90/10 for risky changes

### 4. Test Duration

- Run tests for at least 1-2 weeks
- Ensure statistical significance
- Consider seasonal variations

### 5. One Variable Per Test

- Test one change at a time
- Makes results clear and actionable
- Easier to analyze

## Statistics and Analysis

### Conversion Rate

Calculated as:
```
Conversion Rate = (Conversions / Assignments) × 100
```

### Improvement

Calculated as:
```
Improvement = Variant B Rate - Variant A Rate
```

### Statistical Significance

For production, consider:
- Minimum sample size (e.g., 1000+ per variant)
- Statistical significance testing (p-value < 0.05)
- Confidence intervals

## Database Migration

After creating models:

```bash
python manage.py makemigrations ab_testing
python manage.py migrate ab_testing
```

## Troubleshooting

### Variant Not Assigned

- Check test status is "active"
- Check test dates (start_date, end_date)
- Check middleware is in MIDDLEWARE
- Check session is created

### Conversion Not Recorded

- Verify test name matches
- Check user/session_id is correct
- Check conversion_goal matches
- Check assignment exists

### Inconsistent Assignment

- Ensure consistent user/session_id
- Check hash calculation
- Verify no test changes during active period

## Advanced Usage

### Multiple Tests

Users can be in multiple tests simultaneously:

```django
{% if request.ab_variants.test1 == 'B' and request.ab_variants.test2 == 'A' %}
    {# Specific combination #}
{% endif %}
```

### Test Dependencies

For dependent tests, check variant in code:

```python
if request.ab_variants.get('test1') == 'B':
    # Run secondary test
    variant2 = get_variant_for_test('test2', user=request.user)
```

### Custom Conversion Tracking

Track conversions with additional data:

```python
assignment = UserVariantAssignment.objects.get(
    test__name='homepage_cta',
    user=request.user
)
assignment.record_conversion()
# Could extend to store additional conversion metadata
```

## Security Considerations

- Tests run for authenticated and anonymous users
- Variant assignment is deterministic (no user manipulation)
- Conversion tracking requires valid assignment
- Statistics API requires authentication

## Performance

- Middleware queries are optimized with indexes
- Assignment lookup is cached by Django
- Use select_related for test queries
- Consider caching for frequently accessed tests

