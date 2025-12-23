# Real-Time Dashboard Setup Guide

This guide explains how to set up and use the real-time dashboard with Django Channels for streaming live KPI updates.

## Overview

The real-time dashboard streams live KPI updates via WebSockets, including:
- **Leads per minute**: Real-time lead creation rate
- **Conversion rate**: Percentage of leads that convert
- **Events per minute**: Website event activity
- **Active sessions**: Currently active user sessions
- **Consent rate**: User consent acceptance rate
- **Time to conversion**: Average time for leads to convert

### Department Ownership

Each dashboard widget is governed by the Kenya-mandated departments to keep SLA routing, escalations, and insights consistent with the ecosystem controls:

| Dashboard Focus | Primary Department | Supporting Departments | Notes |
| --- | --- | --- | --- |
| Leads / Conversion KPIs | Marketing & Customer Acquisition | Sales, Customer Service & After Sales | Marketing drives campaigns; Sales uses the feed for follow-up prioritization |
| Events & Sessions | Information Technology & Security | Marketing & Customer Acquisition | IT monitors telemetry health; Marketing inspects funnel drop-offs |
| Consent Metrics | Legal & Compliance | Customer Service & After Sales, Marketing | Legal tracks compliance posture; customer teams handle remediation |
| Lead Source Breakdown | Marketing & Customer Acquisition | Sales | Connects paid media to Sales-owned pipelines |
| Active Deals / Reservations (custom panels) | Sales Department | Finance & Accounting, Land Inventory & Listings | Sales coordinates reservations; Finance monitors cash flow impact |
| Collections / Receipts Panels | Finance & Accounting | Customer Service & After Sales | Finance owns receipting data; customer teams answer payment questions |
| Project Delivery Readiness (custom panels) | Survey, Planning & Project Delivery | Land Inventory & Listings, Procurement & Administration | Tracks beaconing, utilities, logistics, and listing gates |
| Risk & Exceptions Stream | Risk, Internal Controls & Audit | Executive & Strategy, IT & Security | Surfaces fraud alerts, overrides, SLA breaches |

Dashboards should tag each widget with the department slug (`department_slug`) so RBAC, notifications, and alert rules inherit consistent ownership metadata.

## Architecture

- **Django Channels**: WebSocket framework
- **Redis**: Channel layer backend
- **Celery**: Periodic KPI calculation and broadcasting
- **React Frontend**: WebSocket client

## Prerequisites

1. **Redis**: Running Redis server
2. **Django Channels**: Already installed
3. **Celery**: Already configured

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

Dependencies:
- `channels==4.0.0`
- `channels-redis==4.1.0`
- `daphne==4.0.0` (ASGI server)

### 2. Configure Redis

Ensure Redis is running:

```bash
# Start Redis (if not running)
redis-server
```

Update `.env` if needed:
```bash
CHANNEL_LAYERS_REDIS_HOST=redis://localhost:6379/1
```

### 3. Run Migrations

```bash
python manage.py migrate
```

### 4. Run ASGI Server

For development, use Daphne instead of `runserver`:

```bash
daphne -b 0.0.0.0 -p 8000 marketing_site.asgi:application
```

Or use `runserver` (which also supports Channels in Django 4.2+):
```bash
python manage.py runserver
```

### 5. Start Celery Worker and Beat

```bash
# Terminal 1: Celery Worker
celery -A marketing_site worker -l info

# Terminal 2: Celery Beat (for periodic updates)
celery -A marketing_site beat -l info
```

## WebSocket Endpoint

- **URL**: `ws://localhost:8000/ws/dashboard/kpis/`
- **Protocol**: WebSocket
- **Authentication**: JWT token via query string

### Connection URL with Token

```
ws://localhost:8000/ws/dashboard/kpis/?token=YOUR_JWT_TOKEN
```

## React Frontend Integration

### Installation

```bash
npm install reconnecting-websocket
# or
npm install socket.io-client
```

### React Component Example

```jsx
import React, { useState, useEffect, useRef } from 'react';
import ReconnectingWebSocket from 'reconnecting-websocket';

const Dashboard = () => {
  const [kpis, setKpis] = useState(null);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef(null);

  useEffect(() => {
    // Get JWT token (from localStorage, context, etc.)
    const token = localStorage.getItem('jwt_token');
    const wsUrl = `ws://localhost:8000/ws/dashboard/kpis/?token=${token}`;

    // Create WebSocket connection
    wsRef.current = new ReconnectingWebSocket(wsUrl);

    wsRef.current.onopen = () => {
      console.log('WebSocket connected');
      setConnected(true);
    };

    wsRef.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'kpi_update') {
        setKpis(data.data);
      } else if (data.type === 'pong') {
        // Handle pong response
        console.log('Pong received');
      }
    };

    wsRef.current.onerror = (error) => {
      console.error('WebSocket error:', error);
      setConnected(false);
    };

    wsRef.current.onclose = () => {
      console.log('WebSocket disconnected');
      setConnected(false);
    };

    // Cleanup on unmount
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  // Send ping to keep connection alive
  useEffect(() => {
    if (!connected) return;

    const pingInterval = setInterval(() => {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({
          type: 'ping',
          timestamp: new Date().toISOString(),
        }));
      }
    }, 30000); // Every 30 seconds

    return () => clearInterval(pingInterval);
  }, [connected]);

  if (!kpis) {
    return <div>Loading KPIs...</div>;
  }

  return (
    <div className="dashboard">
      <div className="status">
        Status: {connected ? '🟢 Connected' : '🔴 Disconnected'}
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <h3>Leads Per Minute</h3>
          <div className="kpi-value">{kpis.leads.per_minute}</div>
          <div className="kpi-label">Last 60 minutes</div>
        </div>

        <div className="kpi-card">
          <h3>Conversion Rate</h3>
          <div className="kpi-value">{kpis.conversion.rate_recent}%</div>
          <div className="kpi-label">Recent (60 min)</div>
        </div>

        <div className="kpi-card">
          <h3>Total Leads Today</h3>
          <div className="kpi-value">{kpis.leads.total_today}</div>
          <div className="kpi-label">Today</div>
        </div>

        <div className="kpi-card">
          <h3>Conversion Rate Today</h3>
          <div className="kpi-value">{kpis.conversion.rate_today}%</div>
          <div className="kpi-label">Today</div>
        </div>

        <div className="kpi-card">
          <h3>Events Per Minute</h3>
          <div className="kpi-value">{kpis.events.per_minute}</div>
          <div className="kpi-label">Last 60 minutes</div>
        </div>

        <div className="kpi-card">
          <h3>Active Sessions</h3>
          <div className="kpi-value">{kpis.sessions.active}</div>
          <div className="kpi-label">Last 5 minutes</div>
        </div>

        <div className="kpi-card">
          <h3>Consent Rate</h3>
          <div className="kpi-value">{kpis.consent.rate_today}%</div>
          <div className="kpi-label">Today</div>
        </div>

        {kpis.conversion.avg_time_to_convert_seconds && (
          <div className="kpi-card">
            <h3>Avg Time to Convert</h3>
            <div className="kpi-value">
              {Math.round(kpis.conversion.avg_time_to_convert_seconds / 60)} min
            </div>
            <div className="kpi-label">Average today</div>
          </div>
        )}
      </div>

      <div className="leads-by-source">
        <h3>Leads by Source (Last Hour)</h3>
        <ul>
          {kpis.leads.by_source.map((source, idx) => (
            <li key={idx}>
              {source.lead_source}: {source.count}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
};

export default Dashboard;
```

### Vanilla JavaScript Example

```javascript
// Get JWT token
const token = localStorage.getItem('jwt_token');
const wsUrl = `ws://localhost:8000/ws/dashboard/kpis/?token=${token}`;

// Create WebSocket connection
const ws = new ReconnectingWebSocket(wsUrl);

ws.onopen = () => {
  console.log('Connected to dashboard WebSocket');
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  if (data.type === 'kpi_update') {
    const kpis = data.data;
    
    // Update UI with KPI data
    document.getElementById('leads-per-minute').textContent = kpis.leads.per_minute;
    document.getElementById('conversion-rate').textContent = kpis.conversion.rate_recent + '%';
    document.getElementById('total-leads-today').textContent = kpis.leads.total_today;
    // ... update other KPIs
  }
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};

ws.onclose = () => {
  console.log('WebSocket disconnected');
};

// Send ping every 30 seconds to keep connection alive
setInterval(() => {
  if (ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({
      type: 'ping',
      timestamp: new Date().toISOString(),
    }));
  }
}, 30000);
```

## Message Format

### Client to Server

**Ping (Keep-alive):**
```json
{
  "type": "ping",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

**Subscribe to KPIs:**
```json
{
  "type": "subscribe",
  "kpis": ["leads", "conversion", "events"]
}
```

### Server to Client

**KPI Update:**
```json
{
  "type": "kpi_update",
  "timestamp": "2024-01-15T10:30:00Z",
  "data": {
    "leads": {
      "per_minute": 2.5,
      "total_recent": 150,
      "total_today": 450,
      "converted_today": 120,
      "by_source": [
        {"lead_source": "website", "count": 80},
        {"lead_source": "social_media", "count": 40}
      ]
    },
    "conversion": {
      "rate_recent": 15.5,
      "rate_today": 26.7,
      "count_recent": 23,
      "count_today": 120,
      "avg_time_to_convert_seconds": 1800.5
    },
    "events": {
      "per_minute": 12.3,
      "total_recent": 738,
      "conversions_recent": 23
    },
    "sessions": {
      "active": 45
    },
    "consent": {
      "rate_today": 85.2,
      "granted_today": 382,
      "total_today": 448
    }
  }
}
```

**Pong Response:**
```json
{
  "type": "pong",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## KPI Calculation

KPIs are calculated by the `calculate_realtime_kpis()` function:

- **Time Window**: Default 60 minutes (configurable)
- **Update Frequency**: Every minute (via Celery Beat)
- **Real-time Window**: 5 minutes for active sessions

### Calculated Metrics

1. **Leads per minute**: Average lead creation rate over time window
2. **Conversion rate**: Percentage of leads converted
3. **Events per minute**: Average event rate
4. **Active sessions**: Unique sessions with activity in last 5 minutes
5. **Consent rate**: Percentage of consents granted
6. **Time to conversion**: Average time from lead creation to conversion
7. **Leads by source**: Breakdown by lead source

## Configuration

### Update Frequency

Modify Celery Beat schedule in `marketing_site/celery.py`:

```python
"broadcast-kpi-updates": {
    "task": "dashboard.broadcast_kpi_updates",
    "schedule": crontab(minute="*"),  # Every minute
    # Or for more frequent updates:
    # "schedule": crontab(minute="*/30"),  # Every 30 seconds
},
```

### Time Window

Modify time window in `dashboard/services.py`:

```python
kpis = calculate_realtime_kpis(time_window_minutes=30)  # 30 minutes
```

## Production Deployment

### Using Daphne

```bash
daphne -b 0.0.0.0 -p 8000 marketing_site.asgi:application
```

### Using Gunicorn + Daphne

For production, you might need:
- Gunicorn for HTTP requests
- Daphne for WebSocket connections
- Or use a reverse proxy (Nginx) to route WebSocket to Daphne

### Nginx Configuration

```nginx
upstream django {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name yourdomain.com;

    location / {
        proxy_pass http://django;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /ws/ {
        proxy_pass http://django;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## Monitoring

### Check WebSocket Connections

Monitor active connections in Django admin or logs.

### Check Celery Tasks

```bash
# Check Celery worker logs
celery -A marketing_site worker -l info

# Check Celery beat logs
celery -A marketing_site beat -l info
```

### Redis Monitoring

```bash
# Check Redis connections
redis-cli INFO clients

# Monitor Redis commands
redis-cli MONITOR
```

## Troubleshooting

### WebSocket Connection Failed

1. **Check Redis**: Ensure Redis is running
2. **Check CORS**: Configure CORS for WebSocket origins
3. **Check Authentication**: Verify JWT token is valid
4. **Check URL**: Ensure WebSocket URL is correct

### No Updates Received

1. **Check Celery Beat**: Ensure beat scheduler is running
2. **Check Task Execution**: Check Celery worker logs
3. **Check Channel Layer**: Verify Redis connection
4. **Check WebSocket Connection**: Verify client is connected

### High CPU Usage

- Reduce update frequency
- Increase time window
- Optimize KPI calculations
- Use database indexes

## Security Considerations

1. **Authentication**: JWT tokens required
2. **CORS**: Configure allowed origins
3. **Rate Limiting**: Consider rate limiting WebSocket connections
4. **Input Validation**: Validate all incoming messages
5. **HTTPS/WSS**: Use secure WebSocket (WSS) in production

## Performance Optimization

1. **Database Queries**: Use `select_related` and `prefetch_related`
2. **Caching**: Cache frequently accessed data
3. **Connection Pooling**: Use connection pooling for Redis
4. **Batch Updates**: Batch multiple KPI updates
5. **Selective Broadcasting**: Only broadcast to subscribed clients

## Additional Resources

- [Django Channels Documentation](https://channels.readthedocs.io/)
- [WebSocket API Documentation](https://developer.mozilla.org/en-US/docs/Web/API/WebSocket)
- [React WebSocket Guide](https://react.dev/reference/react/useEffect)

