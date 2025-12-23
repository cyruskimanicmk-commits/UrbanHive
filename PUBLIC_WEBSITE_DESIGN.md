Public Website Design
===================

The UrbanHive public website provides a comprehensive listings experience for property seekers across Kenya's 47 counties. It features county and sub-county navigation, map and list views, fast filters, demand-based ranking, and seamless integration with the broader ecosystem.

## Core Features

### 1. County Navigation
**Kenyan County Structure**:
- 47 Counties with accurate administrative boundaries
- Sub-county and ward-level navigation
- GPS coordinate-based location services

**Navigation UI**:
```
Kenya Real Estate
├── [County Dropdown] - All 47 counties
├── [Sub-county Filter]
├── [Property Type] - Residential, Commercial, Agribusiness
└── [Quick Search Bar]
```

### 2. Listings Experience

#### List View
**Layout**:
```
┌─────────────────────────────────────────────────────────┐
│ [Sort: Price Low-High] [View: List|Map] [Save Search]   │
│                                                         │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ 🏠 Riverside Plot - 0.5 acres                      │ │
│ │ 📍 Karen, Nairobi                                  │ │
│ │ 💰 KES 8,000,000 | 📏 0.5 acres | 🏗️ Residential    │ │
│ │ ⭐ 4.8 (124 inquiries)                              │ │
│ │ [View Details] [Contact Agent] [♥ Favorite]         │ │
│ └─────────────────────────────────────────────────────┘ │
│                                                         │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ 🏠 Prime Commercial Land - 2 acres                 │ │
│ │ 📍 Westlands, Nairobi                               │ │
│ │ 💰 KES 45,000,000 | 📏 2 acres | 🏢 Commercial       │ │
│ │ ⭐ 4.6 (89 inquiries)                               │ │
│ └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

#### Map View
**Interactive Map Features**:
- Google Maps integration with custom markers
- Plot boundaries overlay (where available)
- Clustering for dense areas
- Satellite/terrain view options
- Distance calculator from major landmarks

**Map Markers**:
- Color-coded by price range
- Size indicates plot size
- Hover shows key details
- Click opens detail modal

### 3. Advanced Filtering System

#### Primary Filters
```jsx
<FilterPanel>
  <PriceRange
    min={500000}
    max={100000000}
    currency="KES"
  />
  <SizeRange
    min={0.1}
    max={100}
    unit="acres"
  />
  <PropertyType
    options={['residential', 'commercial', 'agribusiness']}
  />
  <Availability
    options={['available', 'reserved', 'coming_soon']}
  />
</FilterPanel>
```

#### Advanced Filters
- **Location Filters**: County, sub-county, ward, radius search
- **Property Attributes**: Serviced, access road, topography, zoning
- **Payment Options**: Cash, installment plans, bank finance
- **Amenities**: Borehole, electricity, security, proximity to town
- **Time Filters**: Listed within last 30 days, updated recently

#### Filter Persistence
- URL-based filter state for shareable links
- Saved searches for registered users
- Recent searches history
- Filter suggestions based on user behavior

### 4. Demand-Based Ranking

#### Ranking Algorithm
**Signals** (time-decayed):
- **Inquiries**: Recent contact form submissions (weight: 0.4)
- **Views**: Page views and time spent (weight: 0.2)
- **Favorites**: User saves/bookmarks (weight: 0.2)
- **Reservations**: Confirmed reservations (weight: 0.15)
- **Conversions**: Completed deals (weight: 0.05)

**Time Decay Formula**:
```
score = base_score * e^(-λ * days_since_event)
λ = 0.1 (decay rate for 10% reduction per day)
```

#### Anti-Abuse Controls
- **IP Tracking**: Prevent artificial inflation from single IPs
- **User Authentication**: Require login for certain actions
- **Rate Limiting**: Max 5 inquiries per hour per IP
- **Quality Signals**: Only count meaningful engagements (time > 30s)

#### Dynamic Updates
- Real-time ranking recalculation
- Batch updates every 15 minutes
- Location-based ranking variations
- Seasonal demand adjustments

### 5. Property Detail Pages

#### Hero Section
```
┌─────────────────────────────────────────────────────────┐
│ [Image Carousel]                                        │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ Riverside Estate Plot 45                            │ │
│ │ 📍 Karen, Nairobi | ⭐ 4.8 (156) | 👁️ 2.3K views   │ │
│ │ 💰 KES 8,000,000                                     │ │
│ │ 📏 0.5 acres | 🏠 Residential | 🛣️ Tarmac access     │ │
│ └─────────────────────────────────────────────────────┘ │
│ [♥ Favorite] [📤 Share] [📞 Contact Agent]              │
└─────────────────────────────────────────────────────────┘
```

#### Content Sections
- **Overview**: Key specifications and highlights
- **Location**: Map, nearby amenities, distance calculator
- **Payment Plans**: Available financing options
- **Gallery**: High-resolution images and virtual tours
- **Documents**: Title deed info, survey maps
- **Similar Properties**: Recommendation engine
- **Agent Contact**: Direct messaging and appointment booking

### 6. User Engagement Features

#### Lead Capture
```jsx
<LeadCaptureForm
  onSubmit={handleLeadSubmit}
  fields={[
    'name', 'email', 'phone',
    'interested_in', 'budget', 'timeline'
  ]}
/>
```

#### Saved Searches & Alerts
- Email/SMS notifications for new matching listings
- Price drop alerts
- Similar property recommendations
- Market trend updates

#### User Dashboard (for registered users)
```
My UrbanHive
├── Saved Properties (12)
├── Recent Searches (5)
├── Inquiries Sent (8)
├── Alerts & Notifications
└── Profile Settings
```

### 7. Mobile Optimization

#### Responsive Design
- Mobile-first approach with progressive enhancement
- Touch-optimized controls and gestures
- Native app-like interactions

#### Performance
- Lazy loading of images and content
- Service worker for offline capability
- AMP pages for search engine results
- Core Web Vitals optimization

### 8. SEO & Discovery

#### Search Engine Optimization
- County-specific landing pages
- Structured data markup (JSON-LD)
- Fast loading times (< 3 seconds)
- Mobile-friendly design

#### Social Sharing
- Open Graph meta tags
- WhatsApp sharing
- Property-specific URLs
- QR codes for physical marketing

### 9. Integration Points

#### With Desktop App
- Deep links: `website/listing/{id}` → `desktop/deal/{id}`
- Context preservation across devices
- Unified user authentication

#### With CRM
- Lead data synchronization
- Consent management
- Attribution tracking

#### With Marketing
- Campaign landing pages
- Conversion tracking
- A/B testing framework

## Technical Implementation

### Frontend Architecture
```jsx
// Main App Structure
function App() {
  return (
    <Router>
      <ThemeProvider>
        <AuthProvider>
          <SearchProvider>
            <Layout>
              <Routes>
                <Route path="/" element={<HomePage />} />
                <Route path="/counties/:county" element={<CountyPage />} />
                <Route path="/listings" element={<ListingsPage />} />
                <Route path="/listings/:id" element={<ListingDetail />} />
                <Route path="/search" element={<SearchResults />} />
                <Route path="/dashboard" element={<UserDashboard />} />
              </Routes>
            </Layout>
          </SearchProvider>
        </AuthProvider>
      </ThemeProvider>
    </Router>
  );
}
```

### API Integration
```javascript
// Listings API
const listingsAPI = {
  async getListings(filters) {
    const response = await fetch('/api/listings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(filters)
    });
    return response.json();
  },

  async getListingDetails(id) {
    return fetch(`/api/listings/${id}`).then(r => r.json());
  },

  async submitInquiry(listingId, leadData) {
    return fetch(`/api/listings/${listingId}/inquiry`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(leadData)
    });
  }
};
```

### State Management
```javascript
// Search State
const useSearchStore = create((set, get) => ({
  filters: {
    county: null,
    priceMin: null,
    priceMax: null,
    sizeMin: null,
    sizeMax: null,
    propertyType: null,
    availability: null
  },
  results: [],
  loading: false,
  error: null,

  setFilters: (newFilters) =>
    set(state => ({ filters: { ...state.filters, ...newFilters } })),

  search: async () => {
    set({ loading: true, error: null });
    try {
      const results = await listingsAPI.getListings(get().filters);
      set({ results, loading: false });
    } catch (error) {
      set({ error, loading: false });
    }
  }
}));
```

### Performance Optimizations
- **Image Optimization**: WebP format, responsive images, lazy loading
- **Caching Strategy**: Service worker, browser cache, CDN
- **Bundle Splitting**: Route-based code splitting
- **API Optimization**: GraphQL for efficient data fetching

### Analytics Integration
```javascript
// Tracking Implementation
const analytics = {
  trackListingView: (listingId) => {
    gtag('event', 'listing_view', {
      listing_id: listingId,
      county: currentCounty,
      user_type: isLoggedIn ? 'registered' : 'anonymous'
    });
  },

  trackInquirySubmit: (listingId, leadData) => {
    gtag('event', 'inquiry_submit', {
      listing_id: listingId,
      lead_source: 'website',
      property_type: leadData.propertyType
    });
  }
};
```

## Content Strategy

### Kenya-Specific Content
- County-specific market insights
- Local area guides and amenities
- Regional price trends
- Infrastructure development updates

### User-Generated Content
- Agent reviews and ratings
- User-submitted photos
- Community forums (future feature)
- Local expert articles

## Security Considerations

### Data Protection
- GDPR-compliant lead capture
- Cookie consent management
- Data minimization principles
- Secure form submissions

### Fraud Prevention
- CAPTCHA on forms
- Rate limiting on searches
- Suspicious activity monitoring
- Manual review of high-value inquiries

This public website serves as the primary entry point for property seekers, providing a comprehensive, user-friendly experience that drives qualified leads into the UrbanHive ecosystem while maintaining high performance and security standards.
