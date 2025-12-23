# Next Steps: Database Setup

## ✅ Current Status

- Database configuration template has been added to `.env` file
- Environment variables are configured with defaults:
  - `DB_NAME=urbanhive_rems`
  - `DB_USER=postgres`
  - `DB_HOST=localhost`
  - `DB_PORT=5432`
  - `DB_PASSWORD=` (needs to be set)

## 🔧 Required Actions

### 1. Set Database Password

Edit the `.env` file and set your PostgreSQL password:

```bash
DB_PASSWORD=your_postgres_password
```

**OR** use the database URL format:

```bash
REMS_DB_URL=postgresql://postgres:your_password@localhost:5432/urbanhive_rems
```

### 2. Ensure PostgreSQL is Running

Check if PostgreSQL service is running:

```powershell
Get-Service -Name postgresql*
```

If not running, start it:

```powershell
Start-Service postgresql-x64-XX  # Replace XX with your version
```

### 3. Create Database (if needed)

If the database doesn't exist, create it:

```powershell
# Connect to PostgreSQL
psql -U postgres

# Create database
CREATE DATABASE urbanhive_rems;

# Exit
\q
```

### 4. Test Connection

After setting the password, test the connection:

```powershell
.\venv\Scripts\python.exe test_db_connection.py
```

### 5. Run Migrations

Once the connection test passes, run migrations:

```powershell
# For REMS module
.\venv\Scripts\python.exe manage_rems.py migrate

# Or use the migration script
.\run_migrations.ps1
```

## 🚀 Quick Setup Script

You can also use the interactive setup script:

```powershell
.\setup_postgres_database.ps1
```

This will:
- Prompt for database credentials
- Update the `.env` file
- Test the connection automatically

## 📝 Alternative: Use Database URL

Instead of individual variables, you can use a single URL in `.env`:

```bash
REMS_DB_URL=postgresql://postgres:your_password@localhost:5432/urbanhive_rems
```

This format: `postgresql://user:password@host:port/database`

## ✅ Verification

After setup, verify everything works:

1. **Test connection**: `.\venv\Scripts\python.exe test_db_connection.py`
2. **Run migrations**: `.\venv\Scripts\python.exe manage_rems.py migrate`
3. **Create superuser**: `.\venv\Scripts\python.exe manage_rems.py createsuperuser`

## 🆘 Troubleshooting

### Connection Failed: "no password supplied"
- Set `DB_PASSWORD` in `.env` file
- Or use `REMS_DB_URL` format

### Connection Failed: "database does not exist"
- Create the database: `CREATE DATABASE urbanhive_rems;`

### Connection Failed: "connection refused"
- Check PostgreSQL is running: `Get-Service postgresql*`
- Verify port 5432 is not blocked by firewall

### psycopg2 Import Error
- Install: `.\venv\Scripts\python.exe -m pip install psycopg2-binary`

