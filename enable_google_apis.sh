#!/bin/bash
# Script to enable Google Workspace APIs using gcloud CLI
# Prerequisites: gcloud CLI installed and authenticated

set -e

echo "=========================================="
echo "Enabling Google Workspace APIs"
echo "=========================================="
echo ""

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo "❌ gcloud CLI is not installed"
    echo "Install from: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# Check if authenticated
if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q .; then
    echo "⚠ Not authenticated with gcloud"
    echo "Run: gcloud auth login"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Get project ID
PROJECT_ID=$(gcloud config get-value project 2>/dev/null)
if [ -z "$PROJECT_ID" ]; then
    echo "⚠ No project set"
    read -p "Enter project ID: " PROJECT_ID
    gcloud config set project "$PROJECT_ID"
fi

echo "Using project: $PROJECT_ID"
echo ""

# List of APIs to enable
APIS=(
    "gmail.googleapis.com"
    "calendar-json.googleapis.com"
    "drive.googleapis.com"
    "docs.googleapis.com"
    "sheets.googleapis.com"
    "slides.googleapis.com"
    "people.googleapis.com"
    "tasks.googleapis.com"
    "chat.googleapis.com"
    "cloudsearch.googleapis.com"
    "admin.googleapis.com"
    "forms.googleapis.com"
    "sites.googleapis.com"
    "vault.googleapis.com"
)

echo "Enabling ${#APIS[@]} APIs..."
echo ""

# Enable each API
ENABLED=0
FAILED=0

for api in "${APIS[@]}"; do
    echo -n "Enabling $api... "
    if gcloud services enable "$api" --project="$PROJECT_ID" 2>/dev/null; then
        echo "✓"
        ((ENABLED++))
    else
        echo "❌"
        ((FAILED++))
    fi
done

echo ""
echo "=========================================="
echo "Summary"
echo "=========================================="
echo "Enabled: $ENABLED"
echo "Failed: $FAILED"
echo ""

if [ $FAILED -eq 0 ]; then
    echo "✓ All APIs enabled successfully!"
    exit 0
else
    echo "⚠ Some APIs failed to enable. Check permissions."
    exit 1
fi















