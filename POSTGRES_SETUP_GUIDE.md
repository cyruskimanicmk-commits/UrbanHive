# PostgreSQL Database Setup Guide

This guide will help you set up your PostgreSQL database environment variables, test the connection, and run migrations.

## Quick Start

### 1. Set Up Environment Variables

Run the setup script to configure your PostgreSQL connection:

```powershell
.\setup_postgres_database.ps1
```

This script will:
- Create or update a `.env` file with your database configuration
- Allow you to choose between individual environment variables or `REMS_DB_URL` format
- Test the database connection
- Verify that everything is working correctly

### 2. Test Database Connection

You can test the connection independently:

```powershell
python test_db_connection.py
```

### 3. Run Migrations

After setting up the database, run migrations:

```powershell
.\run_migrations.ps1
```

Or manually for the REMS module:

```powershell
python manage_rems.py migrate
```

## Environment Variables

You can configure the database connection in two ways:

### Option 1: Individual Environment Variables

Add these to your `.env` file:

```bash
DB_NAME=urbanhive_rems
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
```

### Option 2: Database URL (Recommended)

Use a single `REMS_DB_URL` environment variable:

```bash
REMS_DB_URL=postgresql://postgres:your_password@localhost:5432/urbanhive_rems
```

**Note**: The URL format is: `postgresql://user:password@host:port/database`

## Module-Specific Configuration

Different modules can use different databases:

- **REMS Module**: Uses `REMS_DB_URL` or `DB_NAME`, `DB_USER`, etc.
- **AFMS Module**: Uses `AFMS_DB_URL` or `DB_NAME`, `DB_USER`, etc.
- **Integration Layer**: Uses `INTEGRATION_DB_URL` or `DB_NAME`, `DB_USER`, etc.

## Manual Setup

If you prefer to set up manually:

1. **Create a `.env` file** in the project root:

```bash
# Django Core Settings
SECRET_KEY=dev-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# PostgreSQL Database Configuration
DB_NAME=urbanhive_rems
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432

# Or use database URL
# REMS_DB_URL=postgresql://postgres:your_password@localhost:5432/urbanhive_rems
```

2. **Set environment variables** (optional, if not using .env file):

```powershell
$env:DB_NAME = "urbanhive_rems"
$env:DB_USER = "postgres"
$env:DB_PASSWORD = "your_password"
$env:DB_HOST = "localhost"
$env:DB_PORT = "5432"
```

Or use the database URL:

```powershell
$env:REMS_DB_URL = "postgresql://postgres:your_password@localhost:5432/urbanhive_rems"
```

3. **Test the connection**:

```powershell
python test_db_connection.py
```

4. **Run migrations**:

```powershell
# For REMS module
python manage_rems.py migrate

# For AFMS module
python manage_afms.py migrate

# For Website module
python manage.py migrate
```

## Troubleshooting

### Connection Failed

If you get a connection error:

1. **Check PostgreSQL is running**:
   ```powershell
   # Check if PostgreSQL service is running
   Get-Service -Name postgresql*
   ```

2. **Verify database exists**:
   ```sql
   -- Connect to PostgreSQL and check databases
   psql -U postgres -l
   ```

3. **Create database if needed**:
   ```sql
   CREATE DATABASE urbanhive_rems;
   ```

4. **Check credentials**: Verify username and password are correct

5. **Check firewall**: If connecting to a remote host, ensure port 5432 is open

### psycopg2 Not Installed

If you get an import error:

```powershell
pip install psycopg2-binary
```

### Virtual Environment Not Activated

Make sure your virtual environment is activated:

```powershell
.\venv\Scripts\Activate.ps1
```

## Next Steps

After setting up the database:

1. **Run migrations**: `python manage_rems.py migrate`
2. **Create superuser**: `python manage_rems.py createsuperuser`
3. **Start development server**: `python manage_rems.py runserver`

## Additional Resources

- [PostgreSQL Installation Guide](./POSTGRESQL_INSTALLATION_GUIDE.md)
- [Environment Variables Reference](./ENV_VARIABLES.md)
- [Django Database Documentation](https://docs.djangoproject.com/en/stable/ref/databases/)

