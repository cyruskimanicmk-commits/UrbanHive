# PostgreSQL Password Reset Guide

## Quick Start

Run the PowerShell script to locate PostgreSQL and reset the password:

```powershell
.\reset_postgres_password.ps1
```

**Default New Password:** `#EK91CK94#`

## Custom Options

You can customize the script parameters:

```powershell
# Custom password
.\reset_postgres_password.ps1 -NewPassword "YourNewPassword123"

# Custom username and host
.\reset_postgres_password.ps1 -Username "myuser" -Host "192.168.1.100" -Port 5433
```

## What the Script Does

1. **Locates PostgreSQL Installation**
   - Searches common installation paths
   - Finds `psql.exe` executable
   - Identifies data directory and service name
   - Checks if PostgreSQL is in system PATH

2. **Checks Service Status**
   - Verifies if PostgreSQL service is running
   - Attempts to start the service if stopped

3. **Attempts Automatic Reset**
   - Tries to connect with trust authentication
   - Resets password automatically if possible

4. **Provides Manual Instructions**
   - Multiple methods for manual password reset
   - Step-by-step instructions for each method
   - Clear commands to copy and paste

## Manual Reset Methods

### Method 1: Using pgAdmin (Recommended - Easiest)

1. Open pgAdmin from Start Menu
2. Connect to PostgreSQL server
3. Navigate to: **Servers > PostgreSQL > Login/Group Roles**
4. Right-click **postgres** user > **Properties**
5. Go to **Definition** tab
6. Enter new password: `#EK91CK94#`
7. Click **Save**

### Method 2: Modify pg_hba.conf (Advanced)

**⚠️ Requires Administrator privileges**

1. Open PowerShell as Administrator
2. Stop PostgreSQL service:
   ```powershell
   Stop-Service -Name "postgresql-x64-XX"  # Replace XX with version
   ```
3. Open `pg_hba.conf`:
   ```powershell
   notepad "C:\Program Files\PostgreSQL\XX\data\pg_hba.conf"
   ```
4. Find line: `host    all    all    127.0.0.1/32    md5`
5. Change `md5` to `trust` temporarily
6. Save and start service:
   ```powershell
   Start-Service -Name "postgresql-x64-XX"
   ```
7. Reset password:
   ```powershell
   $env:PGPASSWORD=''; psql -U postgres -c "ALTER USER postgres WITH PASSWORD '#EK91CK94#';"
   ```
8. Change `pg_hba.conf` back to `md5`
9. Restart service:
   ```powershell
   Restart-Service -Name "postgresql-x64-XX"
   ```

### Method 3: Using psql with Current Password

If you know the current password:

```powershell
$env:PGPASSWORD='current_password'
psql -U postgres -h localhost -p 5432 -c "ALTER USER postgres WITH PASSWORD '#EK91CK94#';"
```

### Method 4: Windows Authentication

If PostgreSQL is configured for Windows authentication:

```powershell
psql -U $env:USERNAME -h localhost -p 5432 -c "ALTER USER postgres WITH PASSWORD '#EK91CK94#';"
```

## Verify Password Reset

Test the new password:

```powershell
$env:PGPASSWORD='#EK91CK94#'
psql -U postgres -h localhost -p 5432 -c "SELECT version();"
```

Or test using Python:

```powershell
.\venv\Scripts\python.exe test_db_connection.py
```

## Troubleshooting

### PostgreSQL Not Found

- Install PostgreSQL from: https://www.postgresql.org/download/windows/
- Or ensure PostgreSQL is added to system PATH
- Use pgAdmin method if psql is not available

### Service Won't Start

- Run PowerShell as Administrator
- Check Windows Event Viewer for errors
- Verify PostgreSQL data directory permissions

### Connection Refused

- Ensure PostgreSQL service is running
- Check firewall settings
- Verify port 5432 is not blocked
- Confirm host and port settings

### Permission Denied

- Run PowerShell as Administrator
- Check pg_hba.conf authentication settings
- Verify user has SUPERUSER privileges

## Common PostgreSQL Service Names

- `postgresql-x64-15`
- `postgresql-x64-14`
- `postgresql-x64-13`
- `postgresql-x64-12`

Find your service name:

```powershell
Get-Service | Where-Object { $_.Name -like "*postgres*" }
```

## Security Notes

⚠️ **Important Security Considerations:**

1. **Change Default Password**: Always change the default PostgreSQL password
2. **Use Strong Passwords**: Use complex passwords with special characters
3. **Restore Authentication**: After using `trust` method, always restore `md5` or `scram-sha-256`
4. **Limit Access**: Configure `pg_hba.conf` to restrict access appropriately
5. **Regular Updates**: Keep PostgreSQL updated to latest security patches

## Environment Variables

After resetting the password, update your environment variables:

```powershell
# Set environment variable for current session
$env:PGPASSWORD='#EK91CK94#'

# Or add to .env file
echo "PGPASSWORD=#EK91CK94#" >> .env
```

## Database Connection String

Update your Django settings or connection strings:

```
postgresql://postgres:#EK91CK94#@localhost:5432/your_database
```

Or in Django settings:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'your_database',
        'USER': 'postgres',
        'PASSWORD': '#EK91CK94#',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

## Support

If you encounter issues:

1. Check PostgreSQL logs: `C:\Program Files\PostgreSQL\XX\data\log\`
2. Review Windows Event Viewer
3. Verify network connectivity
4. Check firewall and antivirus settings

