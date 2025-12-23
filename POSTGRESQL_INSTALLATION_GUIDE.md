# PostgreSQL Installation Guide for Windows

## Step 1: Download PostgreSQL

1. Visit the official PostgreSQL download page: https://www.postgresql.org/download/windows/
2. Click on "Download the installer" from EnterpriseDB
3. Download the latest version (PostgreSQL 15 or 16 recommended)

## Step 2: Install PostgreSQL

1. Run the downloaded installer (e.g., `postgresql-16.x-windows-x64.exe`)
2. Follow the installation wizard:
   - **Installation Directory**: Use default (`C:\Program Files\PostgreSQL\16`) or choose your preferred location
   - **Select Components**: Ensure all components are selected (especially "Command Line Tools")
   - **Data Directory**: Use default or choose your preferred location
   - **Password**: Set a password for the `postgres` superuser (remember this!)
   - **Port**: Use default port `5432`
   - **Advanced Options**: Use default locale settings
   - **Pre Installation Summary**: Review and click "Next"
   - **Ready to Install**: Click "Next" to begin installation
   - **Completing the Setup Wizard**: 
     - ✅ Check "Launch Stack Builder at exit" if you want additional tools
     - Click "Finish"

## Step 3: Verify Installation

Open PowerShell and run:

```powershell
psql --version
```

You should see the PostgreSQL version number.

## Step 4: Start PostgreSQL Service

PostgreSQL should start automatically as a Windows service. To verify:

1. Open **Services** (Win + R, type `services.msc`, press Enter)
2. Look for "postgresql-x64-16" (or your version)
3. Ensure it's set to "Running" and "Automatic" startup type

If it's not running:
- Right-click the service → "Start"
- Right-click → "Properties" → Set "Startup type" to "Automatic"

## Step 5: Create Database for UrbanHive

Open PowerShell and run:

```powershell
# Connect to PostgreSQL (you'll be prompted for the postgres user password)
psql -U postgres

# Once connected, create the database
CREATE DATABASE urbanhive_integration;

# Create a user (optional, or use postgres user)
CREATE USER urbanhive_user WITH PASSWORD 'your_password_here';
GRANT ALL PRIVILEGES ON DATABASE urbanhive_integration TO urbanhive_user;

# Exit psql
\q
```

## Step 6: Configure Environment Variables

Create or update your `.env` file in the project root:

```env
# Database Configuration
USE_POSTGRES=True
DB_NAME=urbanhive_integration
DB_USER=postgres
DB_PASSWORD=your_postgres_password_here
DB_HOST=localhost
DB_PORT=5432
```

## Step 7: Install psycopg2-binary

After PostgreSQL is installed, try installing psycopg2-binary again:

```powershell
# Make sure virtual environment is activated
.\venv\Scripts\Activate.ps1

# Install psycopg2-binary
pip install psycopg2-binary
```

If installation still fails, you may need to install Visual Studio Build Tools:
- Download from: https://visualstudio.microsoft.com/downloads/
- Install "Build Tools for Visual Studio 2022"
- Select "C++ build tools" workload

## Alternative: Use psycopg (version 3)

If psycopg2-binary continues to fail, you can try the newer psycopg package:

```powershell
pip install psycopg[binary]
```

Note: This may require updating your Django settings to use the new adapter.

## Troubleshooting

### "psql: command not found"
- Add PostgreSQL bin directory to PATH:
  - Add `C:\Program Files\PostgreSQL\16\bin` to your system PATH
  - Or use full path: `"C:\Program Files\PostgreSQL\16\bin\psql.exe"`

### Connection refused
- Ensure PostgreSQL service is running
- Check firewall settings
- Verify port 5432 is not blocked

### Authentication failed
- Verify username and password
- Check `pg_hba.conf` file in PostgreSQL data directory

## Next Steps

Once PostgreSQL is installed and psycopg2-binary is installed:

1. Run migrations: `python manage.py migrate ai_integration`
2. Seed AI routing data: `python manage.py seed_ai_routing`
3. Run Django checks: `python manage.py check`


