#!/bin/bash
set -e

# Create logs directory if it doesn't exist
mkdir -p logs

echo "Setting up UrbanHive development environment..."

# Copy .env.example to .env if .env doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo "Please update the .env file with your configuration and run this script again."
    exit 1
fi

# Load environment variables
echo "Loading environment variables..."
set -a
source .env
set +a

# Build and start containers
echo "Starting Docker containers..."
docker-compose up -d --build

# Wait for PostgreSQL to be ready
echo "Waiting for PostgreSQL to be ready..."
until docker-compose exec db pg_isready -U $POSTGRES_USER; do
    echo "Waiting for PostgreSQL..."
    sleep 2
done

# Run migrations
echo "Running database migrations..."
docker-compose exec web python manage.py migrate

# Create superuser if it doesn't exist
echo "Creating superuser..."
docker-compose exec web python manage.py shell -c "\
from django.contrib.auth import get_user_model; \
User = get_user_model(); \
if not User.objects.filter(username='admin').exists(): \
    User.objects.create_superuser('admin', 'admin@example.com', 'admin')"

# Collect static files
echo "Collecting static files..."
docker-compose exec web python manage.py collectstatic --noinput

echo ""
==================================================================
UrbanHive development environment is now set up and running!

Access the application at: http://localhost:8000
Admin interface: http://localhost:8000/admin
  - Username: admin
  - Password: admin

To stop the application, run: docker-compose down
==================================================================
"""
