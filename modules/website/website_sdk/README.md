# UrbanHive Unified Tracking SDK

Complete client-side tracking solution for UrbanHive websites and landing pages.

## Features

- 🎯 **Unified Event Tracking** - Standardized event names across all platforms
- 📊 **Meta Pixel Integration** - Facebook/Instagram conversion tracking
- 📈 **Google Analytics 4** - GA4 measurement protocol support
- 🎪 **Google Ads** - Conversion tracking and remarketing
- 🔄 **Server-Side Events** - Events sent to backend for Meta CAPI & GA4
- 🍪 **Attribution Tracking** - UTM parameters, fbclid, gclid persistence
- 📝 **Lead Capture** - Built-in form tracking and lead submission
- ✅ **Consent Management** - GDPR/Kenya Data Protection Act compliant

## Quick Start

### 1. Add the SDK to your page

```html
<!-- Add before </head> -->
<script>
  window.UH_CONFIG = {
    apiUrl: 'https://api.urbanhive.co.ke',
    metaPixelId: 'YOUR_PIXEL_ID',
    ga4MeasurementId: 'G-XXXXXXXXXX',
    googleAdsId: 'AW-XXXXXXXXX',
    debug: false,
  };
</script>
<script src="https://cdn.urbanhive.co.ke/sdk/urbanhive-tracking-sdk.min.js" async></script>
```

### 2. Manual Initialization (Alternative)

```javascript
const tracker = new UrbanHiveSDK({
  apiUrl: 'https://api.urbanhive.co.ke',
  debug: true,
});

tracker.init({
  metaPixelId: 'YOUR_PIXEL_ID',
  ga4MeasurementId: 'G-XXXXXXXXXX',
});
```

## Tracking Events

### Page Views

```javascript
// Automatic on page load, or manual:
urbanHive.trackPageView();

// With custom properties
urbanHive.trackPageView({
  page_category: 'listings',
  location: 'Nairobi',
});
```

### Listing Views

```javascript
urbanHive.trackListingView('listing-uuid-here', {
  listing_name: 'Plot in Machakos',
  price: 1500000,
  location: 'Machakos',
});
```

### Search

```javascript
urbanHive.trackSearch('land in nairobi', {
  location: 'Nairobi',
  min_price: 500000,
  max_price: 2000000,
}, 15); // 15 results
```

### Lead Submission

```javascript
await urbanHive.trackLeadSubmit({
  email: 'john@example.com',
  phone: '0712345678',
  first_name: 'John',
  listing_id: 'listing-uuid',
  form_id: 'contact-form',
});
```

### Site Visit Booking

```javascript
urbanHive.trackVisitBook('listing-uuid', '2024-12-25', {
  time_slot: '10:00 AM',
});
```

### WhatsApp Click

```javascript
urbanHive.trackWhatsAppClick('+254712345678', {
  listing_id: 'listing-uuid',
});
```

### Custom Events

```javascript
urbanHive.trackEvent('DownloadBrochure', {
  listing_id: 'listing-uuid',
  brochure_type: 'pdf',
});
```

## Lead Capture

### Full Lead Submission

```javascript
urbanHive.submitLead({
  email: 'john@example.com',
  phone: '0712345678',
  first_name: 'John',
  last_name: 'Doe',
  listing_id: 'listing-uuid',
  form_id: 'inquiry-form',
  form_name: 'Listing Inquiry',
  consent: {
    marketing: true,
    email: true,
    sms: true,
    whatsapp: true,
  },
  custom_fields: {
    budget: '1-2M',
    timeline: '3 months',
  },
}, {
  onSuccess: (result) => {
    console.log('Lead created:', result.id);
    // Show thank you message
  },
  onError: (error) => {
    console.error('Failed:', error);
  },
});
```

## Consent Management

```javascript
// Set consent preferences
urbanHive.setConsent({
  analytics: true,
  marketing: true,
  personalization: false,
});

// Check consent
if (urbanHive.hasConsent('marketing')) {
  // Show personalized content
}
```

## Attribution Tracking

The SDK automatically captures and persists:

- **UTM Parameters**: `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`
- **Click IDs**: `gclid` (Google), `fbclid` (Facebook), `ttclid` (TikTok), `li_fat_id` (LinkedIn)
- **Referrer URL**
- **Landing Page URL**

### Get Attribution Data

```javascript
const attribution = urbanHive.getAttribution();
console.log(attribution.first_touch); // First visit attribution
console.log(attribution.last_touch);  // Most recent visit attribution
```

### Get Identifiers

```javascript
const ids = urbanHive.getIdentifiers();
console.log(ids.client_id);   // Persistent client ID
console.log(ids.session_id);  // Session ID
console.log(ids.fbp);         // Facebook browser pixel ID
console.log(ids.fbc);         // Facebook click ID cookie
```

## Standard Event Names

| Event | Description | Meta Event | Google Event |
|-------|-------------|------------|--------------|
| `PageView` | Page view | PageView | page_view |
| `ListingView` | Listing detail view | ViewContent | view_item |
| `Search` | Property search | Search | search |
| `FormStarted` | Form focus | - | form_start |
| `FormCompleted` | Form submission | - | form_submit |
| `LeadSubmit` | Lead captured | Lead | generate_lead |
| `VisitBook` | Site visit booked | Schedule | schedule |
| `WhatsAppClick` | WhatsApp clicked | Contact | contact |
| `CallRequest` | Call requested | Contact | contact |

## Configuration Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `apiUrl` | string | - | Backend API URL |
| `metaPixelId` | string | - | Meta/Facebook Pixel ID |
| `ga4MeasurementId` | string | - | GA4 Measurement ID (G-XXXX) |
| `googleAdsId` | string | - | Google Ads ID (AW-XXXX) |
| `debug` | boolean | false | Enable console logging |
| `enableServerTracking` | boolean | true | Send events to backend |
| `enableMetaPixel` | boolean | true | Enable Meta Pixel |
| `enableGA4` | boolean | true | Enable GA4 |
| `autoTrackPageView` | boolean | true | Auto-track page views |
| `autoTrackForms` | boolean | true | Auto-track form interactions |
| `cookieExpiry` | number | 365 | Cookie expiry in days |
| `sessionTimeout` | number | 30 | Session timeout in minutes |

## Next.js Integration

```jsx
// pages/_app.js or app/layout.js
import Script from 'next/script';

export default function RootLayout({ children }) {
  return (
    <html>
      <head>
        <Script id="uh-config" strategy="beforeInteractive">
          {`
            window.UH_CONFIG = {
              apiUrl: '${process.env.NEXT_PUBLIC_API_URL}',
              metaPixelId: '${process.env.NEXT_PUBLIC_META_PIXEL_ID}',
              ga4MeasurementId: '${process.env.NEXT_PUBLIC_GA4_ID}',
              debug: ${process.env.NODE_ENV === 'development'},
            };
          `}
        </Script>
        <Script 
          src="/sdk/urbanhive-tracking-sdk.js" 
          strategy="afterInteractive"
        />
      </head>
      <body>{children}</body>
    </html>
  );
}
```

### Track Page Views on Navigation

```jsx
// components/Analytics.jsx
'use client';

import { usePathname, useSearchParams } from 'next/navigation';
import { useEffect } from 'react';

export function Analytics() {
  const pathname = usePathname();
  const searchParams = useSearchParams();

  useEffect(() => {
    if (window.urbanHive) {
      window.urbanHive.trackPageView();
    }
  }, [pathname, searchParams]);

  return null;
}
```

## Server-Side Event Flow

```
┌─────────────────┐     ┌──────────────────┐     ┌────────────────┐
│   Website SDK   │────▶│  Event Gateway   │────▶│   Meta CAPI    │
│                 │     │   (Backend)      │     └────────────────┘
│  - Meta Pixel   │     │                  │
│  - GA4 gtag     │     │  - Deduplication │     ┌────────────────┐
│  - Server POST  │     │  - Enrichment    │────▶│  GA4 MP API    │
└─────────────────┘     │  - AFMS Gate     │     └────────────────┘
                        └──────────────────┘
```

## Browser Support

- Chrome 60+
- Firefox 55+
- Safari 11+
- Edge 79+

## File Size

- Unminified: ~15KB
- Minified: ~6KB
- Gzipped: ~2KB
