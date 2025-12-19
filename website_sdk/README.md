# UrbanHive Website SDK

JavaScript SDK for lead capture and event tracking on landing pages and marketing website.

## Installation

```html
<script src="https://cdn.urbanhive.com/sdk/v1/urbanhive-sdk.js"></script>
```

Or via npm:
```bash
npm install @urbanhive/website-sdk
```

## Usage

```javascript
// Initialize SDK
const urbanhive = new UrbanHiveSDK({
  apiUrl: 'https://api.urbanhive.com',
  pixelId: 'YOUR_META_PIXEL_ID',
  googleAdsId: 'YOUR_GOOGLE_ADS_ID',
});

// Track page view
urbanhive.trackPageView();

// Submit lead form
urbanhive.submitLead({
  email: 'user@example.com',
  phone: '+254712345678',
  first_name: 'John',
  last_name: 'Doe',
  source: 'landing_page',
  consent: {
    marketing: true,
    analytics: true,
  },
});

// Track custom event
urbanhive.trackEvent('form_started', {
  form_id: 'contact-form-1',
});
```


