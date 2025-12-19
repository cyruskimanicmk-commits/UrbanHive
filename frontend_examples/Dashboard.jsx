/**
 * React Dashboard Component for Real-Time KPI Updates
 * 
 * Usage:
 * 1. Install dependencies: npm install reconnecting-websocket
 * 2. Import and use this component
 * 3. Ensure JWT token is stored in localStorage
 */

import React, { useState, useEffect, useRef } from 'react';
import ReconnectingWebSocket from 'reconnecting-websocket';

const Dashboard = () => {
  const [kpis, setKpis] = useState(null);
  const [connected, setConnected] = useState(false);
  const [projects, setProjects] = useState([]);
  const [error, setError] = useState(null);
  const wsRef = useRef(null);

  useEffect(() => {
    // Get JWT token (adjust based on your auth implementation)
    const token = localStorage.getItem('jwt_token') || sessionStorage.getItem('jwt_token');
    
    if (!token) {
      setError('No authentication token found. Please login first.');
      return;
    }

    // WebSocket URL with authentication token
    const wsUrl = `ws://localhost:8000/ws/dashboard/kpis/?token=${token}`;

    // Create WebSocket connection with reconnection
    wsRef.current = new ReconnectingWebSocket(wsUrl, [], {
      maxRetries: 10,
      connectionTimeout: 4000,
      maxReconnectionDelay: 10000,
      minReconnectionDelay: 1000,
      reconnectionDelayGrowFactor: 1.3,
    });

    wsRef.current.onopen = () => {
      console.log('WebSocket connected to dashboard');
      setConnected(true);
      setError(null);
    };

    wsRef.current.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        
        if (data.type === 'kpi_update') {
          setKpis(data.data);
          setError(null);
        } else if (data.type === 'pong') {
          console.log('Pong received:', data.timestamp);
        } else {
          console.log('Unknown message type:', data.type);
        }
      } catch (err) {
        console.error('Error parsing WebSocket message:', err);
        setError('Error parsing server message');
      }
    };

    wsRef.current.onerror = (error) => {
      console.error('WebSocket error:', error);
      setError('WebSocket connection error');
      setConnected(false);
    };

    wsRef.current.onclose = (event) => {
      console.log('WebSocket disconnected:', event.code, event.reason);
      setConnected(false);
      
      if (event.code !== 1000) {
        setError('Connection lost. Reconnecting...');
      }
    };

    // Cleanup on unmount
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  // Fetch projects (public) to demonstrate domain integration
  useEffect(() => {
    async function fetchProjects() {
      try {
        const res = await fetch('/api/projects/');
        const data = await res.json();
        setProjects(data.results || data);
      } catch (e) {
        // ignore
      }
    }
    fetchProjects();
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

  if (error && !connected) {
    return (
      <div className="dashboard-error">
        <h2>Dashboard Connection Error</h2>
        <p>{error}</p>
        <button onClick={() => window.location.reload()}>Retry</button>
      </div>
    );
  }

  if (!kpis) {
    return (
      <div className="dashboard-loading">
        <div className="spinner"></div>
        <p>Loading dashboard data...</p>
      </div>
    );
  }

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <h1>Real-Time Marketing Dashboard</h1>
        <div className="connection-status">
          <span className={`status-indicator ${connected ? 'connected' : 'disconnected'}`}>
            {connected ? '🟢' : '🔴'}
          </span>
          <span>{connected ? 'Connected' : 'Disconnected'}</span>
        </div>
      </div>

      <div className="kpi-grid">
        {/* Leads Per Minute */}
        <div className="kpi-card">
          <div className="kpi-icon">📊</div>
          <h3>Leads Per Minute</h3>
          <div className="kpi-value">{kpis.leads.per_minute}</div>
          <div className="kpi-label">Last 60 minutes</div>
          <div className="kpi-detail">Total: {kpis.leads.total_recent}</div>
        </div>

        {/* Conversion Rate */}
        <div className="kpi-card">
          <div className="kpi-icon">🎯</div>
          <h3>Conversion Rate</h3>
          <div className="kpi-value">{kpis.conversion.rate_recent}%</div>
          <div className="kpi-label">Recent (60 min)</div>
          <div className="kpi-detail">
            {kpis.conversion.count_recent} converted
          </div>
        </div>

        {/* Total Leads Today */}
        <div className="kpi-card">
          <div className="kpi-icon">📈</div>
          <h3>Total Leads Today</h3>
          <div className="kpi-value">{kpis.leads.total_today}</div>
          <div className="kpi-label">Today</div>
          <div className="kpi-detail">
            {kpis.leads.converted_today} converted
          </div>
        </div>

        {/* Conversion Rate Today */}
        <div className="kpi-card">
          <div className="kpi-icon">✅</div>
          <h3>Conversion Rate Today</h3>
          <div className="kpi-value">{kpis.conversion.rate_today}%</div>
          <div className="kpi-label">Today</div>
          <div className="kpi-detail">
            {kpis.conversion.count_today} total conversions
          </div>
        </div>

        {/* Events Per Minute */}
        <div className="kpi-card">
          <div className="kpi-icon">⚡</div>
          <h3>Events Per Minute</h3>
          <div className="kpi-value">{kpis.events.per_minute}</div>
          <div className="kpi-label">Last 60 minutes</div>
          <div className="kpi-detail">
            {kpis.events.total_recent} total events
          </div>
        </div>

        {/* Active Sessions */}
        <div className="kpi-card">
          <div className="kpi-icon">👥</div>
          <h3>Active Sessions</h3>
          <div className="kpi-value">{kpis.sessions.active}</div>
          <div className="kpi-label">Last 5 minutes</div>
        </div>

        {/* Consent Rate */}
        <div className="kpi-card">
          <div className="kpi-icon">✓</div>
          <h3>Consent Rate</h3>
          <div className="kpi-value">{kpis.consent.rate_today}%</div>
          <div className="kpi-label">Today</div>
          <div className="kpi-detail">
            {kpis.consent.granted_today} / {kpis.consent.total_today}
          </div>
        </div>

        {/* Average Time to Convert */}
        {kpis.conversion.avg_time_to_convert_seconds && (
          <div className="kpi-card">
            <div className="kpi-icon">⏱️</div>
            <h3>Avg Time to Convert</h3>
            <div className="kpi-value">
              {Math.round(kpis.conversion.avg_time_to_convert_seconds / 60)} min
            </div>
            <div className="kpi-label">Average today</div>
            <div className="kpi-detail">
              {Math.round(kpis.conversion.avg_time_to_convert_seconds)} seconds
            </div>
          </div>
        )}
      </div>

      {/* Leads by Source */}
      {kpis.leads.by_source && kpis.leads.by_source.length > 0 && (
        <div className="leads-by-source">
          <h2>Leads by Source (Last Hour)</h2>
          <div className="source-list">
            {kpis.leads.by_source.map((source, idx) => (
              <div key={idx} className="source-item">
                <span className="source-name">{source.lead_source}</span>
                <span className="source-count">{source.count}</span>
                <div className="source-bar">
                  <div
                    className="source-bar-fill"
                    style={{
                      width: `${(source.count / kpis.leads.total_recent) * 100}%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="dashboard-footer">
        <p>Last updated: {new Date(kpis.timestamp).toLocaleString()}</p>
      </div>
    </div>
  );
};

export default Dashboard;

