# Desktop App Sync Agent Design

## Overview

The desktop real estate management application uses an offline-first architecture with hybrid sync capabilities.

## Architecture

```
Desktop App (Electron + React + SQLite)
    │
    ├─► Local SQLite Database
    │   ├─► leads table
    │   ├─► change_log table (tracks all local changes)
    │   └─► sync_state table (tracks sync status)
    │
    ├─► Sync Agent (runs periodically when online)
    │   ├─► Push changes to integration layer
    │   ├─► Pull changes from integration layer
    │   └─► Conflict resolution
    │
    └─► WebSocket Client (real-time updates when online)
        └─► Receives push notifications from integration layer
```

## Database Schema

### leads table
```sql
CREATE TABLE leads (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    phone TEXT,
    first_name TEXT,
    last_name TEXT,
    status TEXT,
    source TEXT,
    consent_status TEXT,
    created_at TEXT,
    updated_at TEXT,
    last_synced_at TEXT,
    sync_status TEXT DEFAULT 'pending'
);
```

### change_log table
```sql
CREATE TABLE change_log (
    id TEXT PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    action TEXT NOT NULL,  -- 'create', 'update', 'delete'
    fields TEXT,  -- JSON string of changed fields
    timestamp TEXT NOT NULL,
    synced INTEGER DEFAULT 0,  -- 0 = not synced, 1 = synced
    sync_error TEXT
);
```

### sync_state table
```sql
CREATE TABLE sync_state (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at TEXT
);
```

## Sync Flow

### 1. Local Changes
When user creates/updates a lead locally:
1. Update `leads` table
2. Insert record into `change_log` table
3. Mark lead `sync_status = 'pending'`

### 2. Push Changes (when online)
```javascript
async function pushChanges() {
  // Get unsynced changes
  const changes = await db.query(`
    SELECT * FROM change_log 
    WHERE synced = 0 
    ORDER BY timestamp ASC
  `);
  
  if (changes.length === 0) return;
  
  // Send to integration layer
  const response = await fetch(`${API_URL}/api/v1/sync/push/`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${accessToken}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      device_id: deviceId,
      changes: changes.map(change => ({
        entity_type: change.entity_type,
        entity_id: change.entity_id,
        action: change.action,
        fields: JSON.parse(change.fields),
        timestamp: change.timestamp,
        change_id: change.id,
      })),
    }),
  });
  
  const result = await response.json();
  
  // Mark changes as synced
  for (const processed of result.processed_changes) {
    if (processed.status === 'processed') {
      await db.query(`
        UPDATE change_log 
        SET synced = 1 
        WHERE id = ?
      `, [processed.change_id]);
    } else {
      // Log error
      await db.query(`
        UPDATE change_log 
        SET sync_error = ? 
        WHERE id = ?
      `, [processed.error, processed.change_id]);
    }
  }
}
```

### 3. Pull Changes (when online)
```javascript
async function pullChanges() {
  const lastSyncAt = await getLastSyncTimestamp();
  
  const response = await fetch(
    `${API_URL}/api/v1/sync/pull/?last_sync_at=${lastSyncAt}&device_id=${deviceId}`,
    {
      headers: {
        'Authorization': `Bearer ${accessToken}`,
      },
    }
  );
  
  const result = await response.json();
  
  // Apply changes locally
  for (const change of result.changes) {
    if (change.entity_type === 'lead') {
      await applyLeadChange(change);
    }
  }
  
  // Update last sync timestamp
  await setLastSyncTimestamp(result.sync_timestamp);
}

async function applyLeadChange(change) {
  const lead = change.data;
  
  // Check for conflicts
  const localLead = await db.query('SELECT * FROM leads WHERE id = ?', [change.entity_id]);
  
  if (localLead && localLead.updated_at > change.timestamp) {
    // Conflict - use conflict resolution
    const resolved = resolveConflict(localLead, lead);
    await db.query(`
      UPDATE leads 
      SET email = ?, phone = ?, first_name = ?, last_name = ?, 
          status = ?, updated_at = ?
      WHERE id = ?
    `, [
      resolved.email,
      resolved.phone,
      resolved.first_name,
      resolved.last_name,
      resolved.status,
      new Date().toISOString(),
      change.entity_id,
    ]);
  } else {
    // No conflict - apply remote change
    await db.query(`
      INSERT OR REPLACE INTO leads 
      (id, email, phone, first_name, last_name, status, updated_at)
      VALUES (?, ?, ?, ?, ?, ?, ?)
    `, [
      lead.id,
      lead.email,
      lead.phone,
      lead.first_name,
      lead.last_name,
      lead.status,
      change.timestamp,
    ]);
  }
}
```

### 4. Conflict Resolution
```javascript
function resolveConflict(local, remote) {
  // Last-write-wins for most fields
  // But preserve important local changes
  
  const resolved = { ...remote };
  
  // If local has notes and remote doesn't, keep local notes
  if (local.notes && !remote.notes) {
    resolved.notes = local.notes;
  }
  
  // Status hierarchy - prefer more advanced status
  const statusHierarchy = ['new', 'contacted', 'qualified', 'site_visit', 'converted'];
  const localIdx = statusHierarchy.indexOf(local.status);
  const remoteIdx = statusHierarchy.indexOf(remote.status);
  
  if (localIdx >= 0 && remoteIdx >= 0) {
    resolved.status = statusHierarchy[Math.max(localIdx, remoteIdx)];
  }
  
  return resolved;
}
```

## WebSocket Real-time Updates

```javascript
// Connect to WebSocket
const ws = new WebSocket(`${WS_URL}/ws/sync/`);

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  
  if (message.type === 'lead_updated') {
    // Apply update locally
    applyLeadChange({
      entity_type: 'lead',
      entity_id: message.lead_id,
      action: 'update',
      data: message.data,
      timestamp: message.timestamp,
    });
  }
};
```

## Sync Schedule

- **When online**: Sync every 30 seconds
- **On app startup**: Full sync
- **After local changes**: Immediate sync attempt
- **When coming online**: Immediate sync

## Error Handling

- Retry with exponential backoff
- Queue failed changes for retry
- Show sync status in UI
- Allow manual sync trigger





