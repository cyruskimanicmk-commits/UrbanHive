#!/usr/bin/env python
"""
Test PostgreSQL database connection.
This script tests the connection using environment variables or REMS_DB_URL.
"""
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

# Load environment variables
from dotenv import load_dotenv
load_dotenv(project_root / '.env')

# Get database configuration
db_name = os.getenv('DB_NAME', 'urbanhive_rems')
db_user = os.getenv('DB_USER', 'postgres')
db_password = os.getenv('DB_PASSWORD', '')
db_host = os.getenv('DB_HOST', 'localhost')
db_port = os.getenv('DB_PORT', '5432')
rems_db_url = os.getenv('REMS_DB_URL')

print('=' * 50)
print('PostgreSQL Database Connection Test')
print('=' * 50)
print()

print('Database Configuration:')
if rems_db_url:
    print('  Using REMS_DB_URL')
    # Mask password in URL
    import re
    masked_url = re.sub(r':([^:@]+)@', r':****@', rems_db_url)
    print(f'  URL: {masked_url}')
else:
    print(f'  Name: {db_name}')
    print(f'  User: {db_user}')
    print(f'  Host: {db_host}')
    print(f'  Port: {db_port}')

print()

# Test connection
try:
    import psycopg2
    from psycopg2 import sql
    
    if rems_db_url:
        # Parse URL
        from urllib.parse import urlparse
        parsed = urlparse(rems_db_url)
        conn_params = {
            'host': parsed.hostname or db_host,
            'port': parsed.port or db_port,
            'database': parsed.path.lstrip('/') or db_name,
            'user': parsed.username or db_user,
            'password': parsed.password or db_password
        }
    else:
        conn_params = {
            'host': db_host,
            'port': db_port,
            'database': db_name,
            'user': db_user,
            'password': db_password
        }
    
    print('Attempting to connect...')
    conn = psycopg2.connect(**conn_params)
    cursor = conn.cursor()
    
    # Test query
    cursor.execute('SELECT version();')
    version = cursor.fetchone()[0]
    print('[OK] Connection successful!')
    print(f'  PostgreSQL version: {version.split(",")[0]}')
    
    # Check if database exists and get info
    cursor.execute('SELECT current_database(), current_user;')
    db_info = cursor.fetchone()
    print(f'  Connected to database: {db_info[0]}')
    print(f'  Connected as user: {db_info[1]}')
    
    # Check Django tables
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' 
        ORDER BY table_name;
    """)
    tables = cursor.fetchall()
    if tables:
        print(f'\n  Found {len(tables)} tables in database')
        if len(tables) <= 10:
            print('  Tables:', ', '.join([t[0] for t in tables]))
        else:
            print('  Tables:', ', '.join([t[0] for t in tables[:10]]), f'... and {len(tables) - 10} more')
    else:
        print('\n  No tables found (database is empty)')
    
    cursor.close()
    conn.close()
    
    print()
    print('=' * 50)
    print('[OK] Database connection test passed!')
    print('=' * 50)
    sys.exit(0)
    
except ImportError:
    print('X psycopg2 not installed.')
    print('  Install it with: pip install psycopg2-binary')
    sys.exit(1)
    
except psycopg2.OperationalError as e:
    print(f'X Connection failed: {e}')
    print()
    print('Troubleshooting:')
    print('  1. Ensure PostgreSQL is running')
    print(f'  2. Check that the database "{db_name}" exists')
    print('  3. Verify username and password are correct')
    print('  4. Check firewall settings if connecting to remote host')
    print('  5. Verify PostgreSQL is listening on the specified port')
    sys.exit(1)
    
except Exception as e:
    print(f'X Error: {e}')
    import traceback
    traceback.print_exc()
    sys.exit(1)

