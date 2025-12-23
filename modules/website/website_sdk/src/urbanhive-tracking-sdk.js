/**
 * UrbanHive Unified Tracking SDK v2.0
 * 
 * Complete client-side tracking solution with:
 * - Meta Pixel integration
 * - Google Analytics 4 / Google Ads
 * - Server-side event gateway
 * - Standardized event naming
 * - UTM and click ID tracking (fbclid, gclid)
 * - Lead capture and form tracking
 * - Consent management
 * 
 * @version 2.0.0
 * @author UrbanHive Development Team
 */
(function(window, document) {
  'use strict';

  // ==========================================================================
  // CONFIGURATION
  // ==========================================================================
  
  const DEFAULT_CONFIG = {
    apiUrl: 'https://api.urbanhive.co.ke',
    debug: false,
    enableServerTracking: true,
    enableMetaPixel: true,
    enableGoogleAds: true,
    enableGA4: true,
    cookieExpiry: 365, // days
    sessionTimeout: 30, // minutes
    retryAttempts: 3,
    retryDelay: 1000, // ms
  };

  // ==========================================================================
  // STANDARD EVENT NAMES (matches server-side UnifiedEventService)
  // ==========================================================================
  
  const StandardEvents = {
    // Page Events
    PAGE_VIEW: 'PageView',
    LISTING_VIEW: 'ListingView',
    LOCATION_PAGE_VIEW: 'LocationPageView',
    SEARCH: 'Search',
    
    // Lead Events
    FORM_STARTED: 'FormStarted',
    FORM_COMPLETED: 'FormCompleted',
    LEAD_SUBMIT: 'LeadSubmit',
    WHATSAPP_CLICK: 'WhatsAppClick',
    CALL_REQUEST: 'CallRequest',
    
    // Engagement Events
    VISIT_BOOK: 'VisitBook',
    VISIT_CONFIRMED: 'VisitConfirmed',
    VISIT_COMPLETED: 'VisitCompleted',
    DOCUMENT_DOWNLOAD: 'DocumentDownload',
    PAYMENT_PLAN_VIEW: 'PaymentPlanView',
    
    // Transaction Events (for client-side reference only - actual conversions are AFMS-gated)
    RESERVATION_REQUEST: 'ReservationRequest',
    DEPOSIT_INITIATED: 'DepositInitiated',
    
    // Custom
    CUSTOM: 'Custom',
  };

  // ==========================================================================
  // UTILITIES
  // ==========================================================================
  
  const Utils = {
    /**
     * Generate a unique ID
     */
    generateId: function(prefix) {
      return prefix + '_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    },

    /**
     * Get or create a cookie
     */
    getCookie: function(name) {
      const value = '; ' + document.cookie;
      const parts = value.split('; ' + name + '=');
      if (parts.length === 2) return parts.pop().split(';').shift();
      return null;
    },

    /**
     * Set a cookie
     */
    setCookie: function(name, value, days) {
      const expires = new Date(Date.now() + days * 24 * 60 * 60 * 1000).toUTCString();
      document.cookie = name + '=' + value + '; expires=' + expires + '; path=/; SameSite=Lax';
    },

    /**
     * Get URL parameters
     */
    getUrlParams: function() {
      const params = new URLSearchParams(window.location.search);
      const result = {};
      for (const [key, value] of params) {
        result[key] = value;
      }
      return result;
    },

    /**
     * Deep merge objects
     */
    merge: function(target, source) {
      const output = Object.assign({}, target);
      if (this.isObject(target) && this.isObject(source)) {
        Object.keys(source).forEach(key => {
          if (this.isObject(source[key])) {
            if (!(key in target))
              Object.assign(output, { [key]: source[key] });
            else
              output[key] = this.merge(target[key], source[key]);
          } else {
            Object.assign(output, { [key]: source[key] });
          }
        });
      }
      return output;
    },

    isObject: function(item) {
      return (item && typeof item === 'object' && !Array.isArray(item));
    },

    /**
     * SHA256 hash for PII (client-side hashing for Meta CAPI)
     */
    sha256: async function(message) {
      if (!message) return '';
      const msgBuffer = new TextEncoder().encode(message.toLowerCase().trim());
      const hashBuffer = await crypto.subtle.digest('SHA-256', msgBuffer);
      const hashArray = Array.from(new Uint8Array(hashBuffer));
      return hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
    },

    /**
     * Normalize phone number to E.164 format (Kenya)
     */
    normalizePhone: function(phone) {
      if (!phone) return '';
      let cleaned = phone.replace(/\D/g, '');
      if (cleaned.startsWith('0')) {
        cleaned = '254' + cleaned.substring(1);
      }
      if (!cleaned.startsWith('254')) {
        cleaned = '254' + cleaned;
      }
      return '+' + cleaned;
    },

    /**
     * Normalize email
     */
    normalizeEmail: function(email) {
      if (!email) return '';
      return email.toLowerCase().trim();
    },
  };

  // ==========================================================================
  // MAIN SDK CLASS
  // ==========================================================================
  
  class UrbanHiveTrackingSDK {
    constructor(config) {
      this.config = Utils.merge(DEFAULT_CONFIG, config || {});
      this.initialized = false;
      this.eventQueue = [];
      this.consent = this._loadConsent();
      
      // Identifiers
      this.clientId = this._getOrCreateClientId();
      this.sessionId = this._getOrCreateSessionId();
      this.userId = null;
      
      // Attribution
      this.attribution = this._captureAttribution();
      
      // Facebook identifiers
      this.fbp = this._getFbp();
      this.fbc = this._getFbc();
      
      this._log('SDK initialized with config:', this.config);
    }

    // ========================================================================
    // INITIALIZATION
    // ========================================================================
    
    /**
     * Initialize the SDK with pixel/tag IDs
     */
    init(options) {
      if (this.initialized) {
        this._log('SDK already initialized');
        return this;
      }

      // Merge options
      this.config = Utils.merge(this.config, options || {});

      // Initialize Meta Pixel
      if (this.config.enableMetaPixel && this.config.metaPixelId) {
        this._initMetaPixel(this.config.metaPixelId);
      }

      // Initialize Google tags
      if (this.config.enableGA4 && this.config.ga4MeasurementId) {
        this._initGA4(this.config.ga4MeasurementId);
      }

      if (this.config.enableGoogleAds && this.config.googleAdsId) {
        this._initGoogleAds(this.config.googleAdsId);
      }

      // Auto-track page view
      if (this.config.autoTrackPageView !== false) {
        this.trackPageView();
      }

      // Set up form tracking
      if (this.config.autoTrackForms !== false) {
        this._setupFormTracking();
      }

      // Process queued events
      this._processQueue();

      this.initialized = true;
      this._log('SDK fully initialized');
      
      return this;
    }

    // ========================================================================
    // CLIENT & SESSION MANAGEMENT
    // ========================================================================
    
    _getOrCreateClientId() {
      let clientId = Utils.getCookie('uh_client_id');
      if (!clientId) {
        clientId = Utils.generateId('uh');
        Utils.setCookie('uh_client_id', clientId, this.config.cookieExpiry);
      }
      return clientId;
    }

    _getOrCreateSessionId() {
      let sessionId = sessionStorage.getItem('uh_session_id');
      let sessionStart = sessionStorage.getItem('uh_session_start');
      
      const now = Date.now();
      const timeout = this.config.sessionTimeout * 60 * 1000;
      
      if (!sessionId || !sessionStart || (now - parseInt(sessionStart)) > timeout) {
        sessionId = Utils.generateId('session');
        sessionStorage.setItem('uh_session_id', sessionId);
        sessionStorage.setItem('uh_session_start', now.toString());
      } else {
        // Extend session
        sessionStorage.setItem('uh_session_start', now.toString());
      }
      
      return sessionId;
    }

    /**
     * Set the user ID (after login/identification)
     */
    setUserId(userId) {
      this.userId = userId;
      this._log('User ID set:', userId);
      return this;
    }

    // ========================================================================
    // ATTRIBUTION CAPTURE
    // ========================================================================
    
    _captureAttribution() {
      const params = Utils.getUrlParams();
      const attribution = {
        // UTM Parameters
        utm_source: params.utm_source || '',
        utm_medium: params.utm_medium || '',
        utm_campaign: params.utm_campaign || '',
        utm_content: params.utm_content || '',
        utm_term: params.utm_term || '',
        
        // Platform Click IDs
        gclid: params.gclid || '',
        fbclid: params.fbclid || '',
        ttclid: params.ttclid || '', // TikTok
        li_fat_id: params.li_fat_id || '', // LinkedIn
        
        // Referrer
        referrer: document.referrer || '',
        
        // Landing page
        landing_page: window.location.href,
      };

      // Store first touch attribution if not exists
      if (!Utils.getCookie('uh_first_touch')) {
        Utils.setCookie('uh_first_touch', JSON.stringify(attribution), this.config.cookieExpiry);
      }

      // Always update last touch
      Utils.setCookie('uh_last_touch', JSON.stringify(attribution), 1); // 1 day

      return attribution;
    }

    _getFirstTouchAttribution() {
      try {
        return JSON.parse(Utils.getCookie('uh_first_touch') || '{}');
      } catch (e) {
        return {};
      }
    }

    _getLastTouchAttribution() {
      try {
        return JSON.parse(Utils.getCookie('uh_last_touch') || '{}');
      } catch (e) {
        return this.attribution;
      }
    }

    // ========================================================================
    // FACEBOOK IDENTIFIERS
    // ========================================================================
    
    _getFbp() {
      // Facebook browser pixel ID
      return Utils.getCookie('_fbp') || '';
    }

    _getFbc() {
      // Facebook click ID from cookie (set when user arrives with fbclid)
      let fbc = Utils.getCookie('_fbc');
      if (!fbc && this.attribution.fbclid) {
        // Create fbc from fbclid
        fbc = 'fb.1.' + Date.now() + '.' + this.attribution.fbclid;
        Utils.setCookie('_fbc', fbc, this.config.cookieExpiry);
      }
      return fbc || '';
    }

    // ========================================================================
    // CONSENT MANAGEMENT
    // ========================================================================
    
    _loadConsent() {
      try {
        return JSON.parse(Utils.getCookie('uh_consent') || '{}');
      } catch (e) {
        return {};
      }
    }

    /**
     * Update consent preferences
     */
    setConsent(preferences) {
      this.consent = Utils.merge(this.consent, preferences);
      Utils.setCookie('uh_consent', JSON.stringify(this.consent), this.config.cookieExpiry);
      
      // Track consent update
      this._sendServerEvent('ConsentUpdated', { consent: this.consent });
      
      this._log('Consent updated:', this.consent);
      return this;
    }

    /**
     * Check if specific tracking is consented
     */
    hasConsent(type) {
      // If no consent stored, default to true (Kenya doesn't require explicit consent for analytics)
      if (Object.keys(this.consent).length === 0) return true;
      return this.consent[type] !== false;
    }

    // ========================================================================
    // PLATFORM INITIALIZATION
    // ========================================================================
    
    _initMetaPixel(pixelId) {
      if (typeof window.fbq !== 'undefined') {
        this._log('Meta Pixel already loaded');
        return;
      }

      !function(f,b,e,v,n,t,s) {
        if(f.fbq)return;n=f.fbq=function(){n.callMethod?
        n.callMethod.apply(n,arguments):n.queue.push(arguments)};
        if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';
        n.queue=[];t=b.createElement(e);t.async=!0;
        t.src=v;s=b.getElementsByTagName(e)[0];
        s.parentNode.insertBefore(t,s)
      }(window, document,'script','https://connect.facebook.net/en_US/fbevents.js');

      fbq('init', pixelId);
      fbq('track', 'PageView');
      
      this._log('Meta Pixel initialized:', pixelId);
    }

    _initGA4(measurementId) {
      if (typeof window.gtag !== 'undefined') {
        this._log('GA4 already loaded');
        return;
      }

      const script = document.createElement('script');
      script.async = true;
      script.src = 'https://www.googletagmanager.com/gtag/js?id=' + measurementId;
      document.head.appendChild(script);

      window.dataLayer = window.dataLayer || [];
      function gtag(){dataLayer.push(arguments);}
      window.gtag = gtag;
      
      gtag('js', new Date());
      gtag('config', measurementId, {
        'client_id': this.clientId,
        'session_id': this.sessionId,
      });

      this._log('GA4 initialized:', measurementId);
    }

    _initGoogleAds(googleAdsId) {
      if (typeof window.gtag === 'undefined') {
        this._log('gtag not available for Google Ads');
        return;
      }

      gtag('config', googleAdsId);
      this._log('Google Ads initialized:', googleAdsId);
    }

    // ========================================================================
    // EVENT TRACKING
    // ========================================================================
    
    /**
     * Track a page view
     */
    trackPageView(options = {}) {
      const eventData = {
        page_url: window.location.href,
        page_path: window.location.pathname,
        page_title: document.title,
        referrer: document.referrer,
        ...options,
      };

      this._trackEvent(StandardEvents.PAGE_VIEW, eventData);
      return this;
    }

    /**
     * Track a listing view
     */
    trackListingView(listingId, options = {}) {
      const eventData = {
        listing_id: listingId,
        content_type: 'listing',
        ...options,
      };

      this._trackEvent(StandardEvents.LISTING_VIEW, eventData, {
        metaEventName: 'ViewContent',
        metaParams: {
          content_type: 'product',
          content_ids: [listingId],
        },
      });
      
      return this;
    }

    /**
     * Track a search
     */
    trackSearch(searchQuery, filters = {}, resultCount = 0) {
      const eventData = {
        search_query: searchQuery,
        filters: filters,
        result_count: resultCount,
      };

      this._trackEvent(StandardEvents.SEARCH, eventData, {
        metaEventName: 'Search',
        metaParams: {
          search_string: searchQuery,
        },
      });
      
      return this;
    }

    /**
     * Track form start
     */
    trackFormStart(formId, formName = '') {
      this._trackEvent(StandardEvents.FORM_STARTED, {
        form_id: formId,
        form_name: formName,
      });
      
      return this;
    }

    /**
     * Track form completion (without lead data)
     */
    trackFormComplete(formId, formName = '') {
      this._trackEvent(StandardEvents.FORM_COMPLETED, {
        form_id: formId,
        form_name: formName,
      });
      
      return this;
    }

    /**
     * Track lead submission
     */
    async trackLeadSubmit(leadData, options = {}) {
      // Hash PII for Meta CAPI
      const hashedEmail = await Utils.sha256(Utils.normalizeEmail(leadData.email));
      const hashedPhone = await Utils.sha256(Utils.normalizePhone(leadData.phone));

      const eventData = {
        lead_id: leadData.lead_id || null,
        form_id: leadData.form_id || '',
        form_name: leadData.form_name || '',
        listing_id: leadData.listing_id || null,
        location_id: leadData.location_id || null,
        ...options,
      };

      // User data for server-side tracking (hashed)
      const userData = {
        email: leadData.email,
        phone: Utils.normalizePhone(leadData.phone),
        first_name: leadData.first_name || '',
        last_name: leadData.last_name || '',
        hashed_email: hashedEmail,
        hashed_phone: hashedPhone,
      };

      this._trackEvent(StandardEvents.LEAD_SUBMIT, eventData, {
        metaEventName: 'Lead',
        metaParams: {
          content_name: leadData.form_name || 'Lead Form',
        },
        userData: userData,
      });

      return this;
    }

    /**
     * Track WhatsApp click
     */
    trackWhatsAppClick(phoneNumber, options = {}) {
      this._trackEvent(StandardEvents.WHATSAPP_CLICK, {
        phone_number: phoneNumber,
        ...options,
      });
      
      return this;
    }

    /**
     * Track call request
     */
    trackCallRequest(options = {}) {
      this._trackEvent(StandardEvents.CALL_REQUEST, options);
      return this;
    }

    /**
     * Track site visit booking
     */
    trackVisitBook(listingId, scheduledDate, options = {}) {
      const eventData = {
        listing_id: listingId,
        scheduled_date: scheduledDate,
        ...options,
      };

      this._trackEvent(StandardEvents.VISIT_BOOK, eventData, {
        metaEventName: 'Schedule',
      });
      
      return this;
    }

    /**
     * Track custom event
     */
    trackEvent(eventName, properties = {}) {
      this._trackEvent(eventName, properties);
      return this;
    }

    // ========================================================================
    // INTERNAL EVENT PROCESSING
    // ========================================================================
    
    _trackEvent(eventName, properties = {}, options = {}) {
      if (!this.initialized && eventName !== StandardEvents.PAGE_VIEW) {
        // Queue event for later
        this.eventQueue.push({ eventName, properties, options });
        this._log('Event queued:', eventName);
        return;
      }

      // Build full event data
      const eventData = {
        event_name: eventName,
        timestamp: new Date().toISOString(),
        client_id: this.clientId,
        session_id: this.sessionId,
        user_id: this.userId,
        
        // Attribution
        ...this._getLastTouchAttribution(),
        
        // Facebook identifiers
        fbp: this.fbp,
        fbc: this.fbc,
        
        // Page context
        page_url: window.location.href,
        page_path: window.location.pathname,
        user_agent: navigator.userAgent,
        
        // Event properties
        properties: properties,
        
        // User data (for server-side)
        user_data: options.userData || null,
      };

      this._log('Tracking event:', eventName, eventData);

      // Send to Meta Pixel
      if (this.config.enableMetaPixel && typeof window.fbq !== 'undefined' && this.hasConsent('analytics')) {
        const metaEventName = options.metaEventName || eventName;
        const metaParams = options.metaParams || properties;
        fbq('track', metaEventName, metaParams);
      }

      // Send to Google Analytics / Ads
      if ((this.config.enableGA4 || this.config.enableGoogleAds) && typeof window.gtag !== 'undefined' && this.hasConsent('analytics')) {
        gtag('event', eventName, {
          ...properties,
          send_to: this.config.ga4MeasurementId,
        });
      }

      // Send to server-side event gateway
      if (this.config.enableServerTracking) {
        this._sendServerEvent(eventName, eventData);
      }
    }

    _sendServerEvent(eventName, eventData) {
      const endpoint = this.config.apiUrl + '/api/v1/events/track/';
      
      // Use Beacon API for reliability (works even on page unload)
      if (navigator.sendBeacon) {
        const blob = new Blob([JSON.stringify(eventData)], { type: 'application/json' });
        navigator.sendBeacon(endpoint, blob);
      } else {
        // Fallback to fetch
        fetch(endpoint, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(eventData),
          keepalive: true,
        }).catch(error => {
          this._log('Error sending event:', error);
        });
      }
    }

    _processQueue() {
      while (this.eventQueue.length > 0) {
        const event = this.eventQueue.shift();
        this._trackEvent(event.eventName, event.properties, event.options);
      }
    }

    // ========================================================================
    // FORM TRACKING
    // ========================================================================
    
    _setupFormTracking() {
      document.addEventListener('focusin', (e) => {
        const form = e.target.closest('form');
        if (form && !form.dataset.uhFormStarted) {
          form.dataset.uhFormStarted = 'true';
          const formId = form.id || form.name || 'unknown_form';
          this.trackFormStart(formId, form.dataset.formName || '');
        }
      });

      document.addEventListener('submit', (e) => {
        const form = e.target;
        if (form.tagName === 'FORM') {
          const formId = form.id || form.name || 'unknown_form';
          this.trackFormComplete(formId, form.dataset.formName || '');
        }
      });
    }

    // ========================================================================
    // LEAD CAPTURE
    // ========================================================================
    
    /**
     * Submit a lead to the backend
     */
    async submitLead(leadData, options = {}) {
      const firstTouch = this._getFirstTouchAttribution();
      const lastTouch = this._getLastTouchAttribution();

      const payload = {
        // Lead data
        email: leadData.email,
        phone: Utils.normalizePhone(leadData.phone),
        first_name: leadData.first_name || '',
        last_name: leadData.last_name || '',
        
        // Listing interest
        listing_id: leadData.listing_id || null,
        location_id: leadData.location_id || null,
        
        // Attribution
        first_touch_source: firstTouch.utm_source,
        first_touch_medium: firstTouch.utm_medium,
        first_touch_campaign: firstTouch.utm_campaign,
        first_touch_gclid: firstTouch.gclid,
        first_touch_fbclid: firstTouch.fbclid,
        
        last_touch_source: lastTouch.utm_source,
        last_touch_medium: lastTouch.utm_medium,
        last_touch_campaign: lastTouch.utm_campaign,
        
        // Identifiers
        client_id: this.clientId,
        session_id: this.sessionId,
        fbp: this.fbp,
        fbc: this.fbc,
        
        // Form info
        form_id: leadData.form_id || '',
        form_name: leadData.form_name || '',
        
        // Consent
        consent: leadData.consent || this.consent,
        
        // Custom fields
        custom_fields: leadData.custom_fields || {},
      };

      try {
        const response = await fetch(this.config.apiUrl + '/api/v1/leads/create/', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(payload),
        });

        const result = await response.json();

        if (response.ok) {
          // Track lead submit event
          await this.trackLeadSubmit({
            ...leadData,
            lead_id: result.id,
          });

          if (options.onSuccess) {
            options.onSuccess(result);
          }
        } else {
          throw new Error(result.error || 'Failed to submit lead');
        }

        return result;

      } catch (error) {
        this._log('Error submitting lead:', error);
        if (options.onError) {
          options.onError(error);
        }
        throw error;
      }
    }

    // ========================================================================
    // UTILITIES
    // ========================================================================
    
    _log(...args) {
      if (this.config.debug) {
        console.log('[UrbanHive SDK]', ...args);
      }
    }

    /**
     * Get all current attribution data
     */
    getAttribution() {
      return {
        first_touch: this._getFirstTouchAttribution(),
        last_touch: this._getLastTouchAttribution(),
        current: this.attribution,
      };
    }

    /**
     * Get all identifiers
     */
    getIdentifiers() {
      return {
        client_id: this.clientId,
        session_id: this.sessionId,
        user_id: this.userId,
        fbp: this.fbp,
        fbc: this.fbc,
      };
    }
  }

  // ==========================================================================
  // EXPORT
  // ==========================================================================
  
  // Expose to window
  window.UrbanHiveSDK = UrbanHiveTrackingSDK;
  window.UH_EVENTS = StandardEvents;

  // Auto-initialize if config is present
  if (window.UH_CONFIG) {
    window.urbanHive = new UrbanHiveTrackingSDK(window.UH_CONFIG);
    window.urbanHive.init();
  }

  // AMD
  if (typeof define === 'function' && define.amd) {
    define(function() { return UrbanHiveTrackingSDK; });
  }

  // CommonJS
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = UrbanHiveTrackingSDK;
  }

})(window, document);









