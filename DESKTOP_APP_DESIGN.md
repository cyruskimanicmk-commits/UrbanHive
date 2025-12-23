Desktop Real Estate Management System
===================================

The UrbanHive desktop application provides offline-first real estate management capabilities with hybrid sync. Built with Electron, it enables field operations, deal management, and comprehensive project oversight while maintaining data consistency across online and offline states.

## Core Architecture

### Technology Stack
- **Framework**: Electron (v25+) with Node.js backend
- **Frontend**: React 18 with TypeScript
- **State Management**: Zustand for client state, SQLite for local data
- **Sync Engine**: Custom hybrid sync with conflict resolution
- **Mapping**: Mapbox GL JS for offline-capable maps
- **Database**: SQLite with migrations and indexing

### Application Structure
```
urbanhive-desktop/
├── main/                 # Electron main process
│   ├── main.js
│   ├── preload.js
│   └── services/
├── renderer/             # React frontend
│   ├── src/
│   ├── public/
│   └── build/
├── shared/               # Shared utilities
│   ├── db/
│   ├── sync/
│   └── models/
└── resources/            # Platform-specific assets
```

## Offline-First Design

### Data Storage Strategy
```sql
-- Local SQLite Schema
CREATE TABLE entities (
  id TEXT PRIMARY KEY,
  type TEXT NOT NULL,
  data TEXT NOT NULL, -- JSON blob
  version INTEGER NOT NULL,
  created_at DATETIME NOT NULL,
  updated_at DATETIME NOT NULL,
  synced_at DATETIME NULL,
  sync_status TEXT DEFAULT 'pending'
);

CREATE TABLE sync_log (
  id TEXT PRIMARY KEY,
  entity_id TEXT NOT NULL,
  operation TEXT NOT NULL,
  data TEXT NOT NULL,
  timestamp DATETIME NOT NULL,
  server_version INTEGER NULL
);

CREATE INDEX idx_entities_type ON entities(type);
CREATE INDEX idx_entities_synced ON entities(synced_at);
CREATE INDEX idx_sync_log_entity ON sync_log(entity_id);
```

### Offline Capabilities
- **Read Operations**: Full CRUD on local data
- **Write Operations**: Queued for sync with optimistic updates
- **Conflict Resolution**: Client-wins, server-wins, or manual merge
- **Data Synchronization**: Bidirectional sync with compression
- **File Attachments**: Local caching with lazy upload

### Sync Engine Architecture
```javascript
class SyncEngine {
  constructor(localDB, apiClient) {
    this.localDB = localDB;
    this.apiClient = apiClient;
    this.syncQueue = new PQueue({ concurrency: 3 });
  }

  async syncEntity(entityId, strategy = 'client_wins') {
    const localEntity = await this.localDB.getEntity(entityId);
    const serverEntity = await this.apiClient.getEntity(entityId);

    if (this.hasConflict(localEntity, serverEntity)) {
      const resolved = await this.resolveConflict(
        localEntity,
        serverEntity,
        strategy
      );
      await this.applyResolution(resolved);
    }

    await this.markSynced(entityId);
  }

  async resolveConflict(local, server, strategy) {
    switch (strategy) {
      case 'client_wins':
        return local;
      case 'server_wins':
        return server;
      case 'manual':
        return await this.showConflictDialog(local, server);
      default:
        return this.mergeEntities(local, server);
    }
  }
}
```

## User Interface Design

### Main Application Layout
```
┌─────────────────────────────────────────────────────────┐
│ [UrbanHive Desktop] [User: John Doe] [Online|Offline] [Sync Status] │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────┬───────────────────────────────────────┐ │
│ │ Navigation  │ Main Content Area                     │ │
│ │             │                                       │ │
│ │ 📊 Dashboard │ [Page Content]                       │ │
│ │ 🏠 Projects  │                                       │ │
│ │ 📋 Listings  │                                       │ │
│ │ 🤝 Deals     │                                       │ │
│ │ 💰 Finance   │                                       │ │
│ │ 👥 Contacts  │                                       │ │
│ │ 📍 Field     │                                       │ │
│ │ ⚙️ Settings  │                                       │ │
│ └─────────────┘───────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

### Key Screens

#### Dashboard
```
Dashboard
├── Recent Activity
│   ├── New leads (3)
│   ├── Pending approvals (2)
│   ├── Overdue tasks (1)
├── Key Metrics
│   ├── Active deals: 24
│   ├── Revenue this month: KES 45M
│   ├── Pending payments: KES 12M
├── Quick Actions
│   ├── [Create Lead]
│   ├── [New Listing]
│   ├── [Schedule Site Visit]
└── Notifications
    ├── Sync completed
    ├── New message from client
    ├── Task due tomorrow
```

#### Project Management
```
Project: Riverside Estate
├── Overview
│   ├── Status: Active
│   ├── Total plots: 150
│   ├── Available: 45
│   ├── Reserved: 23
│   └── Sold: 82
├── Recent Activity
│   ├── Plot 45 reserved by John Doe
│   ├── Listing published for Block A
│   ├── Site visit scheduled for tomorrow
└── Actions
    ├── [Create Listing]
    ├── [Import Survey Data]
    ├── [Generate Report]
    └── [Archive Project]
```

#### Deal Management
```
Deal Details - John Doe - Plot 45
├── Client Information
│   ├── Name: John Doe
│   ├── Phone: +254 712 345 678
│   ├── Email: john@example.com
│   └── KYC Status: Verified
├── Property Details
│   ├── Project: Riverside Estate
│   ├── Plot: 45
│   ├── Size: 0.5 acres
│   └── Price: KES 8,000,000
├── Payment Schedule
│   ├── Total: KES 8,000,000
│   ├── Deposit: KES 2,000,000 (paid)
│   ├── Monthly: KES 400,000
│   └── Remaining: KES 6,000,000
└── Actions
    ├── [Record Payment]
    ├── [Send Reminder]
    ├── [Generate Contract]
    └── [Close Deal]
```

## Field Operations Module

### Offline Map Functionality
- **Base Maps**: Pre-downloaded OpenStreetMap tiles
- **Plot Boundaries**: Cached GeoJSON overlays
- **GPS Integration**: Device GPS with accuracy indicators
- **Offline Search**: Local place name database

### Site Visit Management
```javascript
// Site Visit Workflow
class SiteVisitManager {
  async startVisit(plotId, clientId) {
    const location = await this.getCurrentLocation();

    return {
      visit_id: uuid(),
      plot_id: plotId,
      client_id: clientId,
      start_time: new Date(),
      start_location: location,
      checkpoints: [],
      photos: [],
      notes: ''
    };
  }

  async recordCheckpoint(visitId, checkpoint) {
    const location = await this.getCurrentLocation();
    const photo = await this.capturePhoto();

    return {
      timestamp: new Date(),
      location: location,
      photo_path: photo.path,
      notes: checkpoint.notes,
      checklist_items: checkpoint.items
    };
  }
}
```

### Survey Data Collection
- **GPS Coordinates**: High-accuracy positioning
- **Photo Capture**: Timestamped, geo-tagged images
- **Measurement Tools**: Distance, area calculation
- **Offline Forms**: Structured data collection
- **Data Export**: CSV/XML formats for CAD integration

## Synchronization System

### Sync States
- **Online**: Real-time sync with 5-second intervals
- **Slow Connection**: Batch sync every 5 minutes
- **Offline**: Queue operations for next connection
- **Conflict State**: Manual resolution required

### Sync Dashboard
```
Synchronization Status
├── Last Sync: 2 minutes ago
├── Pending Changes: 15
├── Conflicts: 2 (needs resolution)
├── Data Usage: 45 MB this session
└── [Force Sync] [Resolve Conflicts] [Go Offline]
```

### Conflict Resolution UI
```
Data Conflict Detected
Entity: Deal #1234 - John Doe

Server Version (Last updated: 10:30 AM)
├── Status: Reserved
├── Price: KES 8,000,000
└── Agent: Jane Smith

Local Version (Modified: 11:00 AM)
├── Status: Active
├── Price: KES 8,500,000
└── Agent: Jane Smith

[ ] Use server version
[ ] Use local version
[ ] Manual merge
[Resolve Conflict]
```

## Security Implementation

### Local Data Protection
- **Database Encryption**: SQLCipher for SQLite
- **File Encryption**: AES-256 for attachments
- **Key Management**: Device-bound encryption keys
- **Secure Delete**: Overwrite deleted files

### Authentication
- **Device Binding**: Hardware-based authentication
- **Biometric Support**: Fingerprint/Face ID integration
- **Session Management**: Automatic logout on inactivity
- **Offline Tokens**: Cached authentication for offline use

### Network Security
- **Certificate Pinning**: Prevent MITM attacks
- **TLS 1.3**: Encrypted communication
- **Request Signing**: HMAC-SHA256 for API calls
- **Rate Limiting**: Client-side rate limiting

## Performance Optimization

### Memory Management
- **Lazy Loading**: Components loaded on demand
- **Image Optimization**: Progressive loading, WebP format
- **Database Indexing**: Optimized queries for common operations
- **Background Processing**: Non-blocking operations

### Storage Optimization
- **Data Compression**: LZ4 compression for sync payloads
- **Attachment Management**: LRU cache with size limits
- **Database Vacuum**: Regular maintenance to reclaim space
- **Incremental Sync**: Only sync changed data

### Battery Optimization
- **Background Sync**: Intelligent scheduling based on usage patterns
- **GPS Optimization**: Low-power location tracking
- **Screen Optimization**: Adaptive refresh rates
- **Process Management**: Suspend inactive processes

## Integration Points

### With Public Website
- **Deep Links**: `website/listing/123` opens in desktop app
- **Lead Sync**: Website inquiries appear in desktop CRM
- **Status Updates**: Listing status changes sync bidirectionally

### With Finance System
- **Receipt Sync**: Desktop payments trigger finance journal entries
- **Approval Workflow**: Finance approvals sync to desktop
- **Reporting**: Desktop data feeds finance reports

### With Mobile/Tablet
- **Cross-Device Sync**: Changes sync across all user devices
- **Offline Continuity**: Work started on one device continues on another
- **Shared Attachments**: Files accessible across devices

## Deployment and Updates

### Auto-Update System
- **Silent Updates**: Background downloads and installation
- **Rollback Capability**: Revert to previous version if issues
- **Staged Rollouts**: Gradual deployment to catch issues
- **User Communication**: Update notifications with changelog

### Platform Support
- **Windows**: MSI installer with auto-updates
- **macOS**: DMG installer with App Store integration
- **Linux**: DEB/RPM packages with repository support

### System Requirements
- **Minimum**: 4GB RAM, 2GB disk space, Windows 10/macOS 10.15
- **Recommended**: 8GB RAM, 5GB disk space, SSD storage
- **Network**: 5Mbps for optimal sync performance

This desktop application provides comprehensive real estate management capabilities while ensuring data availability and consistency in offline environments, with seamless synchronization when connectivity is restored.
