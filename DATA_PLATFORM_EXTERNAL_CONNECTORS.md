# External Data Connector Architecture
## Ingesting and Normalizing External Data Sources

---

## Overview

This document defines the architecture for ingesting external data sources (property indicators, macroeconomic series, competitor pricing, ad platform insights, search trends, Google Maps metadata) and normalizing them to the canonical location hierarchy and schema.

---

## 1. Connector Architecture

### Connector Pattern

**Components:**
- **Connector**: Fetches data from external source
- **Normalizer**: Normalizes to canonical schema
- **Validator**: Validates data quality
- **Storage**: Stores in Raw Zone

**Implementation:**

```python
# Integration Layer: connectors/base_connector.py
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class BaseConnector(ABC):
    """
    Base class for external data connectors
    """
    
    def __init__(self, source_name, api_config):
        self.source_name = source_name
        self.api_config = api_config
        self.normalizer = DataNormalizer()
        self.validator = DataValidator()
    
    @abstractmethod
    def fetch_data(self, date_range, location_filters=None):
        """Fetch data from external source"""
        pass
    
    @abstractmethod
    def normalize(self, raw_data):
        """Normalize to canonical schema"""
        pass
    
    def ingest(self, date_range, location_filters=None):
        """
        Complete ingestion pipeline: fetch → normalize → validate → store
        """
        try:
            # Fetch data
            raw_data = self.fetch_data(date_range, location_filters)
            
            # Normalize
            normalized_data = self.normalize(raw_data)
            
            # Validate
            validation_result = self.validator.validate(normalized_data)
            if not validation_result['valid']:
                raise ValueError(f"Validation failed: {validation_result['errors']}")
            
            # Store in Raw Zone
            self._store_in_raw_zone(normalized_data)
            
            return {
                'status': 'success',
                'records_ingested': len(normalized_data),
                'source': self.source_name
            }
        except Exception as e:
            logger.error(f"Failed to ingest {self.source_name}: {str(e)}")
            return {
                'status': 'failed',
                'error': str(e),
                'source': self.source_name
            }
    
    def _store_in_raw_zone(self, normalized_data):
        """Store normalized data in Raw Zone"""
        from data_platform.models import RawExternalData
        
        for record in normalized_data:
            RawExternalData.objects.create(
                source_name=self.source_name,
                data_type=record['data_type'],
                payload=record['payload'],
                location_key=record.get('location_key'),
                date_key=record.get('date_key'),
                hash=self._compute_hash(record['payload'])
            )
    
    def _compute_hash(self, payload):
        """Compute SHA-256 hash of payload"""
        import hashlib
        import json
        payload_str = json.dumps(payload, sort_keys=True)
        return hashlib.sha256(payload_str.encode()).hexdigest()
```

---

## 2. Property Market Indicators Connector

### Source: Kenya Property Market Reports

**Data Sources:**
- Hass Consult Property Index
- Knight Frank Kenya Market Reports
- Central Bank of Kenya Property Market Reports

**Implementation:**

```python
# Integration Layer: connectors/property_indicators_connector.py
from connectors.base_connector import BaseConnector
from datetime import datetime
import requests

class PropertyIndicatorsConnector(BaseConnector):
    """
    Connector for property market indicators
    """
    
    def __init__(self, api_config):
        super().__init__('property_indicators', api_config)
        self.api_key = api_config.get('api_key')
        self.base_url = api_config.get('base_url')
    
    def fetch_data(self, date_range, location_filters=None):
        """Fetch property indicators"""
        start_date, end_date = date_range
        
        params = {
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'api_key': self.api_key
        }
        
        if location_filters:
            params['county'] = location_filters.get('county_code')
        
        response = requests.get(f"{self.base_url}/indicators", params=params)
        response.raise_for_status()
        
        return response.json()
    
    def normalize(self, raw_data):
        """Normalize to canonical schema"""
        normalized = []
        
        for indicator in raw_data.get('indicators', []):
            # Map to canonical location hierarchy
            location_key = self._map_location(
                county=indicator.get('county'),
                sub_county=indicator.get('sub_county')
            )
            
            normalized_record = {
                'data_type': 'property_indicator',
                'date_key': self._date_to_key(indicator.get('date')),
                'location_key': location_key,
                'payload': {
                    'indicator_type': indicator.get('type'),  # price_index, rental_yield, etc.
                    'value': float(indicator.get('value')),
                    'change_pct': float(indicator.get('change_pct', 0)),
                    'category': indicator.get('category'),  # residential, commercial, land
                    'source': indicator.get('source')
                }
            }
            normalized.append(normalized_record)
        
        return normalized
    
    def _map_location(self, county, sub_county=None):
        """Map to canonical location hierarchy"""
        from data_platform.models import DimLocation
        
        # Map county name to county_code (KE-001 to KE-047)
        county_code = self._county_name_to_code(county)
        
        location = DimLocation.objects.filter(
            county_code=county_code
        ).first()
        
        return location.location_key if location else None
```

---

## 3. Macroeconomic Series Connector

### Source: Central Bank of Kenya

**Data Sources:**
- CBK Economic Indicators API
- Kenya National Bureau of Statistics (KNBS)

**Implementation:**

```python
# Integration Layer: connectors/macro_series_connector.py
from connectors.base_connector import BaseConnector
import requests

class MacroSeriesConnector(BaseConnector):
    """
    Connector for macroeconomic series
    """
    
    def __init__(self, api_config):
        super().__init__('macro_series', api_config)
        self.api_key = api_config.get('api_key')
        self.base_url = api_config.get('base_url')
    
    def fetch_data(self, date_range, location_filters=None):
        """Fetch macroeconomic series"""
        start_date, end_date = date_range
        
        # Fetch multiple series
        series = ['gdp_growth', 'inflation_rate', 'interest_rate', 'exchange_rate']
        
        all_data = []
        for series_name in series:
            params = {
                'series': series_name,
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'api_key': self.api_key
            }
            
            response = requests.get(f"{self.base_url}/series", params=params)
            response.raise_for_status()
            
            data = response.json()
            data['series_name'] = series_name
            all_data.append(data)
        
        return all_data
    
    def normalize(self, raw_data):
        """Normalize to canonical schema"""
        normalized = []
        
        for series_data in raw_data:
            for data_point in series_data.get('data_points', []):
                normalized_record = {
                    'data_type': 'macro_series',
                    'date_key': self._date_to_key(data_point.get('date')),
                    'location_key': None,  # National-level data
                    'payload': {
                        'series_name': series_data.get('series_name'),
                        'value': float(data_point.get('value')),
                        'unit': data_point.get('unit'),
                        'frequency': data_point.get('frequency'),  # monthly, quarterly, annual
                        'source': 'CBK'
                    }
                }
                normalized.append(normalized_record)
        
        return normalized
```

---

## 4. Competitor Pricing Connector

### Source: Public Listings (Where Legally Allowed)

**Data Sources:**
- Public property listing websites
- Real estate portals (with legal consent)

**Implementation:**

```python
# Integration Layer: connectors/competitor_pricing_connector.py
from connectors.base_connector import BaseConnector
import requests
from bs4 import BeautifulSoup

class CompetitorPricingConnector(BaseConnector):
    """
    Connector for competitor pricing (public listings only)
    """
    
    def __init__(self, api_config):
        super().__init__('competitor_pricing', api_config)
        self.sources = api_config.get('sources', [])
        self.legal_consent = api_config.get('legal_consent', False)
    
    def fetch_data(self, date_range, location_filters=None):
        """Fetch competitor pricing (if legally allowed)"""
        if not self.legal_consent:
            raise ValueError("Legal consent required for competitor data")
        
        all_listings = []
        
        for source in self.sources:
            # Fetch public listings
            listings = self._fetch_from_source(source, location_filters)
            all_listings.extend(listings)
        
        return all_listings
    
    def _fetch_from_source(self, source, location_filters):
        """Fetch listings from a specific source"""
        # Implementation depends on source API/scraping
        # Must comply with robots.txt and terms of service
        pass
    
    def normalize(self, raw_data):
        """Normalize to canonical schema"""
        normalized = []
        
        for listing in raw_data:
            # Map to canonical location hierarchy
            location_key = self._map_location(
                county=listing.get('county'),
                locality=listing.get('locality')
            )
            
            normalized_record = {
                'data_type': 'competitor_pricing',
                'date_key': self._date_to_key(listing.get('date')),
                'location_key': location_key,
                'payload': {
                    'listing_id': listing.get('id'),
                    'price_kes': float(listing.get('price', 0)),
                    'size_sqm': float(listing.get('size_sqm', 0)),
                    'price_per_sqm': float(listing.get('price', 0)) / float(listing.get('size_sqm', 1)),
                    'category': listing.get('category'),
                    'source': listing.get('source'),
                    'url': listing.get('url')
                }
            }
            normalized.append(normalized_record)
        
        return normalized
```

---

## 5. Ad Platform Insights Connector

### Sources: Meta Business API, Google Ads API

**Implementation:**

```python
# Integration Layer: connectors/ad_platform_connector.py
from connectors.base_connector import BaseConnector
from facebook_business.api import FacebookAdsApi
from google.ads.googleads.client import GoogleAdsClient

class AdPlatformConnector(BaseConnector):
    """
    Connector for ad platform insights (Meta, Google Ads)
    """
    
    def __init__(self, api_config):
        super().__init__('ad_platform_insights', api_config)
        self.meta_config = api_config.get('meta')
        self.google_config = api_config.get('google_ads')
    
    def fetch_data(self, date_range, location_filters=None):
        """Fetch ad platform insights"""
        start_date, end_date = date_range
        
        all_insights = []
        
        # Fetch Meta insights
        if self.meta_config:
            meta_insights = self._fetch_meta_insights(start_date, end_date)
            all_insights.extend(meta_insights)
        
        # Fetch Google Ads insights
        if self.google_config:
            google_insights = self._fetch_google_ads_insights(start_date, end_date)
            all_insights.extend(google_insights)
        
        return all_insights
    
    def _fetch_meta_insights(self, start_date, end_date):
        """Fetch Meta Business API insights"""
        FacebookAdsApi.init(
            access_token=self.meta_config.get('access_token'),
            app_id=self.meta_config.get('app_id'),
            app_secret=self.meta_config.get('app_secret')
        )
        
        # Fetch campaign insights
        # Implementation depends on Meta API
        pass
    
    def _fetch_google_ads_insights(self, start_date, end_date):
        """Fetch Google Ads API insights"""
        client = GoogleAdsClient.load_from_dict(self.google_config)
        
        # Fetch campaign performance
        # Implementation depends on Google Ads API
        pass
    
    def normalize(self, raw_data):
        """Normalize to canonical schema"""
        normalized = []
        
        for insight in raw_data:
            normalized_record = {
                'data_type': 'ad_platform_insight',
                'date_key': self._date_to_key(insight.get('date')),
                'location_key': self._map_location_from_insight(insight),
                'payload': {
                    'platform': insight.get('platform'),  # meta, google_ads
                    'campaign_id': insight.get('campaign_id'),
                    'ad_set_id': insight.get('ad_set_id'),
                    'ad_id': insight.get('ad_id'),
                    'impressions': int(insight.get('impressions', 0)),
                    'clicks': int(insight.get('clicks', 0)),
                    'spend_kes': float(insight.get('spend', 0)),
                    'conversions': int(insight.get('conversions', 0)),
                    'ctr': float(insight.get('ctr', 0)),
                    'cpc_kes': float(insight.get('cpc', 0)),
                    'cpa_kes': float(insight.get('cpa', 0))
                }
            }
            normalized.append(normalized_record)
        
        return normalized
```

---

## 6. Search Trends Connector

### Source: Google Trends API

**Implementation:**

```python
# Integration Layer: connectors/search_trends_connector.py
from connectors.base_connector import BaseConnector
from pytrends.request import TrendReq

class SearchTrendsConnector(BaseConnector):
    """
    Connector for Google Trends data
    """
    
    def __init__(self, api_config):
        super().__init__('search_trends', api_config)
        self.pytrends = TrendReq(hl='en-KE', tz=180)  # Kenya timezone
    
    def fetch_data(self, date_range, location_filters=None):
        """Fetch Google Trends data"""
        start_date, end_date = date_range
        
        # Keywords related to land/property in Kenya
        keywords = [
            'land for sale kenya',
            'plots for sale nairobi',
            'property kenya',
            'real estate kenya'
        ]
        
        all_trends = []
        
        for keyword in keywords:
            self.pytrends.build_payload(
                kw_list=[keyword],
                timeframe=f"{start_date.strftime('%Y-%m-%d')} {end_date.strftime('%Y-%m-%d')}",
                geo='KE'  # Kenya
            )
            
            trends_data = self.pytrends.interest_over_time()
            all_trends.append({
                'keyword': keyword,
                'data': trends_data.to_dict()
            })
        
        return all_trends
    
    def normalize(self, raw_data):
        """Normalize to canonical schema"""
        normalized = []
        
        for trend_set in raw_data:
            keyword = trend_set.get('keyword')
            data = trend_set.get('data', {})
            
            for date_str, value in data.items():
                normalized_record = {
                    'data_type': 'search_trend',
                    'date_key': self._date_to_key(date_str),
                    'location_key': None,  # National-level
                    'payload': {
                        'keyword': keyword,
                        'interest_score': int(value),  # 0-100
                        'source': 'google_trends'
                    }
                }
                normalized.append(normalized_record)
        
        return normalized
```

---

## 7. Google Maps Metadata Connector

### Source: Google Maps Places API

**Implementation:**

```python
# Integration Layer: connectors/google_maps_connector.py
from connectors.base_connector import BaseConnector
import googlemaps

class GoogleMapsConnector(BaseConnector):
    """
    Connector for Google Maps place metadata
    """
    
    def __init__(self, api_config):
        super().__init__('google_maps', api_config)
        self.gmaps = googlemaps.Client(key=api_config.get('api_key'))
    
    def fetch_data(self, date_range, location_filters=None):
        """Fetch Google Maps place metadata"""
        # Fetch place metadata for locations in our projects
        from data_platform.models import DimLocation, DimProject
        
        locations = DimLocation.objects.all()
        if location_filters:
            if location_filters.get('county_code'):
                locations = locations.filter(county_code=location_filters['county_code'])
        
        all_places = []
        
        for location in locations:
            # Geocode location
            geocode_result = self.gmaps.geocode(
                f"{location.county_name}, Kenya"
            )
            
            if geocode_result:
                place_id = geocode_result[0].get('place_id')
                
                # Get place details
                place_details = self.gmaps.place(
                    place_id=place_id,
                    fields=['name', 'rating', 'user_ratings_total', 'types', 'geometry']
                )
                
                all_places.append({
                    'location_key': location.location_key,
                    'place_data': place_details
                })
        
        return all_places
    
    def normalize(self, raw_data):
        """Normalize to canonical schema"""
        normalized = []
        
        for place_data in raw_data:
            location_key = place_data.get('location_key')
            place = place_data.get('place_data', {}).get('result', {})
            
            normalized_record = {
                'data_type': 'google_maps_metadata',
                'date_key': self._date_to_key(datetime.now()),
                'location_key': location_key,
                'payload': {
                    'place_id': place.get('place_id'),
                    'name': place.get('name'),
                    'rating': float(place.get('rating', 0)),
                    'user_ratings_total': int(place.get('user_ratings_total', 0)),
                    'types': place.get('types', []),
                    'latitude': place.get('geometry', {}).get('location', {}).get('lat'),
                    'longitude': place.get('geometry', {}).get('location', {}).get('lng')
                }
            }
            normalized.append(normalized_record)
        
        return normalized
```

---

## 8. Location Hierarchy Normalization

### Canonical Location Mapping

**Purpose:** Map all external data to canonical 47-county hierarchy

**Implementation:**

```python
# Integration Layer: services/location_normalizer.py
from data_platform.models import DimLocation

class LocationNormalizer:
    """
    Normalizes location data to canonical hierarchy
    """
    
    COUNTY_NAME_MAP = {
        'Nairobi': 'KE-047',
        'Mombasa': 'KE-001',
        'Kisumu': 'KE-042',
        # ... all 47 counties
    }
    
    @staticmethod
    def normalize_location(county_name, sub_county_name=None, ward_name=None):
        """Normalize to canonical location"""
        county_code = LocationNormalizer.COUNTY_NAME_MAP.get(county_name)
        
        if not county_code:
            # Try fuzzy matching
            county_code = LocationNormalizer._fuzzy_match_county(county_name)
        
        location = DimLocation.objects.filter(
            county_code=county_code
        ).first()
        
        if sub_county_name:
            location = DimLocation.objects.filter(
                county_code=county_code,
                sub_county_name=sub_county_name
            ).first()
        
        if ward_name:
            location = DimLocation.objects.filter(
                county_code=county_code,
                ward_name=ward_name
            ).first()
        
        return location.location_key if location else None
    
    @staticmethod
    def _fuzzy_match_county(county_name):
        """Fuzzy match county name to county code"""
        from difflib import get_close_matches
        
        matches = get_close_matches(
            county_name,
            LocationNormalizer.COUNTY_NAME_MAP.keys(),
            n=1,
            cutoff=0.8
        )
        
        if matches:
            return LocationNormalizer.COUNTY_NAME_MAP[matches[0]]
        
        return None
```

---

## 9. Connector Scheduling

### Scheduled Ingestion

**Schedule:**
- **Property Indicators**: Weekly (Monday 02:00 EAT)
- **Macro Series**: Daily (02:00 EAT)
- **Competitor Pricing**: Daily (03:00 EAT) - if legally allowed
- **Ad Platform Insights**: Hourly (:00)
- **Search Trends**: Daily (04:00 EAT)
- **Google Maps Metadata**: Weekly (Sunday 02:00 EAT)

**Implementation:**

```python
# Integration Layer: workers/connector_scheduler.py
from celery import shared_task
from connectors.property_indicators_connector import PropertyIndicatorsConnector
from connectors.macro_series_connector import MacroSeriesConnector
# ... other connectors

@shared_task
def ingest_property_indicators():
    """Weekly ingestion of property indicators"""
    connector = PropertyIndicatorsConnector(api_config)
    date_range = (datetime.now() - timedelta(days=7), datetime.now())
    result = connector.ingest(date_range)
    return result

@shared_task
def ingest_macro_series():
    """Daily ingestion of macroeconomic series"""
    connector = MacroSeriesConnector(api_config)
    date_range = (datetime.now() - timedelta(days=1), datetime.now())
    result = connector.ingest(date_range)
    return result
```

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Integration Layer Team







