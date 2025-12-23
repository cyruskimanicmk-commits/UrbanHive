/**
 * UrbanHive Website SDK
 * Lead capture and event tracking SDK
 */
(function(window) {
  'use strict';

  class UrbanHiveSDK {
    constructor(config) {
      this.apiUrl = config.apiUrl || 'https://api.urbanhive.com';
      this.pixelId = config.pixelId;
      this.googleAdsId = config.googleAdsId;
      this.sessionId = this._generateSessionId();
      this.userId = this._getUserId();
      
      // Initialize Meta Pixel
      if (this.pixelId) {
        this._initMetaPixel();
      }
      
      // Initialize Google Ads
      if (this.googleAdsId) {
        this._initGoogleAds();
      }
      
      // Track page view on load
      if (typeof window !== 'undefined') {
        this.trackPageView();
      }
    }
    
    _generateSessionId() {
      let sessionId = sessionStorage.getItem('urbanhive_session_id');
      if (!sessionId) {
        sessionId = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        sessionStorage.setItem('urbanhive_session_id', sessionId);
      }
      return sessionId;
    }
    
    _getUserId() {
      let userId = localStorage.getItem('urbanhive_user_id');
      if (!userId) {
        userId = 'user_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        localStorage.setItem('urbanhive_user_id', userId);
      }
      return userId;
    }
    
    _initMetaPixel() {
      // Meta Pixel initialization
      !function(f,b,e,v,n,t,s)
      {if(f.fbq)return;n=f.fbq=function(){n.callMethod?
      n.callMethod.apply(n,arguments):n.queue.push(arguments)};
      if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';
      n.queue=[];t=b.createElement(e);t.async=!0;
      t.src=v;s=b.getElementsByTagName(e)[0];
      s.parentNode.insertBefore(t,s)}(window, document,'script',
      'https://connect.facebook.net/en_US/fbevents.js');
      fbq('init', this.pixelId);
      fbq('track', 'PageView');
    }
    
    _initGoogleAds() {
      // Google Ads gtag initialization
      if (typeof window.gtag === 'undefined') {
        const script = document.createElement('script');
        script.async = true;
        script.src = 'https://www.googletagmanager.com/gtag/js?id=' + this.googleAdsId;
        document.head.appendChild(script);
        
        window.dataLayer = window.dataLayer || [];
        function gtag(){dataLayer.push(arguments);}
        window.gtag = gtag;
        gtag('js', new Date());
        gtag('config', this.googleAdsId);
      }
    }
    
    _getUTMParams() {
      const params = new URLSearchParams(window.location.search);
      return {
        utm_source: params.get('utm_source') || '',
        utm_medium: params.get('utm_medium') || '',
        utm_campaign: params.get('utm_campaign') || '',
        utm_term: params.get('utm_term') || '',
        utm_content: params.get('utm_content') || '',
      };
    }
    
    _getClickIds() {
      const params = new URLSearchParams(window.location.search);
      return {
        gclid: params.get('gclid') || '',
        fbclid: params.get('fbclid') || '',
      };
    }
    
    trackPageView() {
      const eventData = {
        event_name: 'page_view',
        event_type: 'page_view',
        session_id: this.sessionId,
        user_id: this.userId,
        properties: {
          url: window.location.href,
          path: window.location.pathname,
          title: document.title,
        },
        ...this._getUTMParams(),
        ...this._getClickIds(),
      };
      
      this._sendEvent(eventData);
      
      // Track in Meta Pixel
      if (this.pixelId && typeof window.fbq !== 'undefined') {
        window.fbq('track', 'PageView');
      }
      
      // Track in Google Ads
      if (this.googleAdsId && typeof window.gtag !== 'undefined') {
        window.gtag('event', 'page_view', {
          page_path: window.location.pathname,
        });
      }
    }
    
    trackEvent(eventName, properties = {}) {
      const eventData = {
        event_name: eventName,
        event_type: 'custom',
        session_id: this.sessionId,
        user_id: this.userId,
        properties: properties,
        ...this._getUTMParams(),
        ...this._getClickIds(),
      };
      
      this._sendEvent(eventData);
      
      // Track in Meta Pixel
      if (this.pixelId && typeof window.fbq !== 'undefined') {
        window.fbq('track', eventName, properties);
      }
      
      // Track in Google Ads
      if (this.googleAdsId && typeof window.gtag !== 'undefined') {
        window.gtag('event', eventName, properties);
      }
    }
    
    submitLead(leadData) {
      const utmParams = this._getUTMParams();
      const clickIds = this._getClickIds();
      
      const payload = {
        email: leadData.email,
        phone: leadData.phone || '',
        first_name: leadData.first_name || '',
        last_name: leadData.last_name || '',
        source: leadData.source || 'website',
        ...utmParams,
        ...clickIds,
        consent: leadData.consent || {},
        form_id: leadData.form_id || '',
        form_name: leadData.form_name || '',
        session_id: this.sessionId,
      };
      
      // Send to API
      fetch(`${this.apiUrl}/api/v1/leads/create/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      })
      .then(response => response.json())
      .then(data => {
        // Track conversion event
        this.trackEvent('lead_submitted', {
          lead_id: data.id,
          form_id: leadData.form_id,
        });
        
        // Track in Meta Pixel
        if (this.pixelId && typeof window.fbq !== 'undefined') {
          window.fbq('track', 'Lead', {
            content_name: 'Lead Form',
          });
        }
        
        // Track in Google Ads
        if (this.googleAdsId && typeof window.gtag !== 'undefined') {
          window.gtag('event', 'conversion', {
            send_to: this.googleAdsId,
          });
        }
        
        // Call success callback if provided
        if (leadData.onSuccess) {
          leadData.onSuccess(data);
        }
      })
      .catch(error => {
        console.error('Error submitting lead:', error);
        if (leadData.onError) {
          leadData.onError(error);
        }
      });
    }
    
    _sendEvent(eventData) {
      // Send event to server-side tracking
      fetch(`${this.apiUrl}/api/v1/events/track/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(eventData),
      }).catch(error => {
        console.error('Error tracking event:', error);
      });
    }
  }

  // Export
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = UrbanHiveSDK;
  } else {
    window.UrbanHiveSDK = UrbanHiveSDK;
  }
})(typeof window !== 'undefined' ? window : this);





