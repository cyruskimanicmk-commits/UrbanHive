# Marketing Tags Management

This Django app provides a model and admin interface for managing marketing tag configurations across multiple environments (development, staging, production).

## Features

- **Multi-Environment Support**: Separate configurations for dev, staging, and production
- **Multiple Tag Types**: Support for GTM, Facebook Pixel, Google Ads, Google Analytics, LinkedIn, Twitter, TikTok, Pinterest, Segment, Hotjar, Mixpanel, Amplitude, and custom tags
- **Admin Interface**: Rich admin interface with filtering, search, and validation
- **Priority System**: Control tag loading order with priority values
- **Active/Inactive Status**: Enable or disable tags without deleting them
- **Validation**: Automatic validation of tag configurations
- **User Tracking**: Track who created and updated each configuration
- **Custom Configuration**: JSON field for additional custom settings
- **Script Support**: Support for custom script URLs and inline code

## Models

### MarketingTagConfig

Main model for storing marketing tag configurations.

#### Key Fields

- **name**: Descriptive name for the configuration
- **tag_type**: Type of tag (GTM, Facebook Pixel, etc.)
- **environment**: Environment (development, staging, production)
- **container_id**: GTM Container ID
- **pixel_id**: Pixel ID (Facebook, LinkedIn, etc.)
- **tracking_id**: Tracking ID (Google Ads, etc.)
- **api_key**: API Key (Segment, Mixpanel, etc.)
- **measurement_id**: Measurement ID (GA4, etc.)
- **is_active**: Whether the configuration is active
- **priority**: Loading order priority
- **custom_config**: JSON field for additional configuration
- **script_url**: URL to external script
- **script_code**: Inline script code

#### Validation

The model automatically validates:
- Required fields based on tag type
- GTM container ID format (GTM-XXXXXXX)
- At least one identifier field must be present

## Admin Interface

### Features

- **Color-coded Displays**: Tag types and environments shown with colors
- **Filtering**: Filter by environment, tag type, active status, priority
- **Search**: Search by name, IDs, keys, notes
- **Validation Status**: Shows if configuration is valid
- **Bulk Actions**: Activate/deactivate multiple tags
- **User Tracking**: Shows who created/updated each configuration

### Access

Navigate to Django Admin > Marketing Tags > Marketing Tag Configurations

## Usage

### Creating Tag Configurations

1. Go to Django Admin
2. Navigate to Marketing Tags > Marketing Tag Configurations
3. Click "Add Marketing Tag Configuration"
4. Fill in the required fields:
   - Name: Descriptive name
   - Tag Type: Select tag type
   - Environment: Select environment
   - Tag-specific ID field (container_id, pixel_id, etc.)
5. Set priority if needed
6. Save

### Retrieving Tags in Code

```python
from marketing_tags.utils import (
    get_tag_config,
    get_all_tags,
    get_tag_dict,
    get_current_environment,
    get_gtm_container_id,
    get_facebook_pixel_id,
)

# Get current environment
env = get_current_environment()  # 'development', 'staging', or 'production'

# Get specific tag
gtm_config = get_tag_config('gtm', environment='production')
if gtm_config:
    container_id = gtm_config.container_id

# Get all active tags for environment
tags = get_all_tags(environment='production', active_only=True)

# Get tags as dictionary
tags_dict = get_tag_dict(environment='production')

# Helper functions
gtm_id = get_gtm_container_id('production')
fb_pixel = get_facebook_pixel_id('production')
```

### Using in Templates

```python
# In your view
from marketing_tags.utils import get_tag_dict

def my_view(request):
    tags = get_tag_dict(environment='production')
    return render(request, 'template.html', {'tags': tags})
```

```html
<!-- In template -->
{% if tags.gtm %}
<!-- Google Tag Manager -->
<script>
  (function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':
  new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],
  j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
  'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
  })(window,document,'script','dataLayer','{{ tags.gtm.tag_id }}');
</script>
{% endif %}
```

## Tag Types Supported

- **GTM (Google Tag Manager)**: Uses `container_id` (format: GTM-XXXXXXX)
- **Facebook Pixel**: Uses `pixel_id`
- **Google Ads**: Uses `tracking_id`
- **Google Analytics**: Uses `measurement_id` or `tracking_id`
- **LinkedIn Insight Tag**: Uses `pixel_id`
- **Twitter Pixel**: Uses `pixel_id`
- **TikTok Pixel**: Uses `pixel_id`
- **Pinterest Pixel**: Uses `pixel_id`
- **Segment**: Uses `api_key`
- **Hotjar**: Uses `tracking_id`
- **Mixpanel**: Uses `api_key`
- **Amplitude**: Uses `api_key`
- **Custom**: Uses `script_url` or `script_code`

## Management Commands

### Validate Tags

```bash
python manage.py validate_tags
```

Options:
- `--environment`: Filter by environment (development, staging, production)
- `--tag-type`: Filter by tag type
- `--active-only`: Only check active configurations

Example:
```bash
python manage.py validate_tags --environment production --active-only
```

## Best Practices

1. **Naming**: Use descriptive names like "GTM Production" or "Facebook Pixel Staging"
2. **Priority**: Set higher priorities for critical tags that need to load first
3. **Environment Separation**: Always have separate configurations for each environment
4. **Validation**: Run `validate_tags` command before deploying
5. **Active Status**: Deactivate instead of deleting when temporarily disabling tags
6. **Notes**: Use notes field to document configuration changes or special requirements

## Examples

### GTM Configuration

```python
MarketingTagConfig.objects.create(
    name="GTM Production",
    tag_type="gtm",
    environment="production",
    container_id="GTM-ABC1234",
    is_active=True,
    priority=100,
)
```

### Facebook Pixel Configuration

```python
MarketingTagConfig.objects.create(
    name="Facebook Pixel Production",
    tag_type="facebook_pixel",
    environment="production",
    pixel_id="123456789012345",
    is_active=True,
    priority=90,
)
```

### Custom Tag Configuration

```python
MarketingTagConfig.objects.create(
    name="Custom Analytics Production",
    tag_type="custom",
    environment="production",
    script_url="https://example.com/analytics.js",
    custom_config={
        "enable_tracking": True,
        "cookie_domain": ".example.com",
    },
    is_active=True,
    priority=80,
)
```

## Database Migration

After creating or modifying models:

```bash
python manage.py makemigrations marketing_tags
python manage.py migrate marketing_tags
```

## Future Enhancements

- API endpoints for tag retrieval
- Template tags for easy template integration
- Export/import functionality
- Version history
- Testing mode (override environment)

