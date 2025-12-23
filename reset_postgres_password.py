#!/usr/bin/env python
"""
Script to reset PostgreSQL password.
This script attempts multiple methods to reset the password.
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

new_password = os.getenv('DB_PASSWORD', '#EK91CK94#')

print('=' * 60)
print('PostgreSQL Password Reset Script')
print('=' * 60)
print()
print(f'Target password: {new_password}')
print()

# Method 1: Try to connect with common default passwords
default_passwords = ['postgres', 'admin', 'password', '', 'root']

print('Method 1: Trying common default passwords...')
import psycopg2

for pwd in default_passwords:
    try:
        print(f'  Trying password: {"(empty)" if not pwd else "***"}')
        conn = psycopg2.connect(
            host='localhost',
            port=5432,
            database='postgres',
            user='postgres',
            password=pwd
        )
        print(f'  ✓ Connected with password: {"(empty)" if not pwd else "***"}')
        
        # Reset password
        cursor = conn.cursor()
        cursor.execute(f"ALTER USER postgres WITH PASSWORD '{new_password}';")
        conn.commit()
        print(f'  ✓ Password reset successfully!')
        cursor.close()
        conn.close()
        
        print()
        print('=' * 60)
        print('SUCCESS: Password has been reset!')
        print('=' * 60)
        sys.exit(0)
        
    except psycopg2.OperationalError as e:
        if 'password authentication failed' in str(e):
            continue
        else:
            print(f'  ✗ Error: {e}')
            break
    except Exception as e:
        print(f'  ✗ Unexpected error: {e}')
        break

print('  ✗ Could not connect with any default password')
print()

# Method 2: Instructions for manual reset
print('=' * 60)
print('Manual Password Reset Instructions')
print('=' * 60)
print()
print('Since automatic password reset failed, please use one of these methods:')
print()
print('OPTION A: Using pgAdmin (if installed)')
print('  1. Open pgAdmin')
print('  2. Connect to your PostgreSQL server')
print('  3. Right-click on "Login/Group Roles" > "postgres"')
print('  4. Go to "Definition" tab')
print(f'  5. Set password to: {new_password}')
print('  6. Click "Save"')
print()
print('OPTION B: Using psql command line')
print('  1. Open Command Prompt or PowerShell as Administrator')
print('  2. Navigate to PostgreSQL bin directory (usually:')
print('     C:\\Program Files\\PostgreSQL\\<version>\\bin)')
print('  3. Run: psql -U postgres')
print('     (This may work if trust authentication is enabled for localhost)')
print('  4. Once connected, run:')
print(f'     ALTER USER postgres WITH PASSWORD \'{new_password}\';')
print('  5. Exit: \\q')
print()
print('OPTION C: Modify pg_hba.conf (Advanced)')
print('  1. Find pg_hba.conf (usually in PostgreSQL data directory)')
print('  2. Find line: host    all    all    127.0.0.1/32    md5')
print('  3. Temporarily change to: host    all    all    127.0.0.1/32    trust')
print('  4. Restart PostgreSQL service')
print('  5. Connect without password and reset password')
print('  6. Change pg_hba.conf back to md5')
print('  7. Restart PostgreSQL service again')
print()
print('OPTION D: Reset via Windows Service')
print('  1. Stop PostgreSQL service')
print('  2. Start PostgreSQL in single-user mode')
print('  3. Connect and reset password')
print('  4. Restart service normally')
print()
print('After resetting the password, run:')
print('  .\\venv\\Scripts\\python.exe test_db_connection.py')
print()

sys.exit(1)

