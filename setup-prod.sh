#!/bin/bash
set -e

# Create logs directory if it doesn't exist
mkdir -p logs

echo "Setting up UrbanHive production environment..."

# Check if .env.prod exists
if [ ! -f .env.prod ]; then
    echo "Error: .env.prod file not found. Please create it based on .env.example"
    exit 1
fi

# Load environment variables
echo "Loading environment variables..."
set -a
source .env.prod
set +a

# Build and start production containers
echo "Building and starting production containers..."
docker-compose -f docker-compose.prod.yml up -d --build

# Wait for PostgreSQL to be ready
echo "Waiting for PostgreSQL to be ready..."
until docker-compose -f docker-compose.prod.yml exec db pg_isready -U $POSTGRES_USER; do
    echo "Waiting for PostgreSQL..."
    sleep 2
done

# Run migrations
echo "Running database migrations..."
docker-compose -f docker-compose.prod.yml exec web python manage.py migrate

# Collect static files
echo "Collecting static files..."
docker-compose -f docker-compose.prod.yml exec web python manage.py collectstatic --noinput

echo ""
==================================================================
UrbanHive production environment is now set up and running!

To check the status of your services, run: docker-compose -f docker-compose.prod.yml ps
To view logs, run: docker-compose -f docker-compose.prod.yml logs -f

To stop the application, run: docker-compose -f docker-compose.prod.yml down
==================================================================
"""
