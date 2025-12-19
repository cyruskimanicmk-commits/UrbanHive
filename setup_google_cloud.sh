# Google Cloud Console Setup Instructions
# This script helps you set up Google Workspace APIs and OAuth credentials

echo "=========================================="
echo "Google Workspace Setup Helper"
echo "=========================================="
echo ""
echo "This will guide you through:"
echo "1. Enabling Google Workspace APIs"
echo "2. Creating OAuth credentials"
echo "3. Configuring OAuth consent screen"
echo ""
echo "Press Enter to open Google Cloud Console..."
read

# Open browser to relevant pages
echo "Opening Google Cloud Console..."

# APIs Library
if command -v xdg-open > /dev/null; then
    xdg-open "https://console.cloud.google.com/apis/library"
elif command -v open > /dev/null; then
    open "https://console.cloud.google.com/apis/library"
else
    echo "Please visit: https://console.cloud.google.com/apis/library"
fi

echo ""
echo "Enable these APIs:"
echo "  - Gmail API"
echo "  - Google Calendar API"
echo "  - Google Drive API"
echo "  - Google Docs API"
echo "  - Google Sheets API"
echo "  - People API"
echo "  - Tasks API"
echo "  - Google Chat API"
echo "  - Google Cloud Search API"
echo "  - Admin SDK API"
echo ""
echo "Press Enter when done..."
read

# OAuth Credentials
if command -v xdg-open > /dev/null; then
    xdg-open "https://console.cloud.google.com/apis/credentials"
elif command -v open > /dev/null; then
    open "https://console.cloud.google.com/apis/credentials"
else
    echo "Please visit: https://console.cloud.google.com/apis/credentials"
fi

echo ""
echo "Create OAuth client ID:"
echo "  1. Click '+ CREATE CREDENTIALS' > 'OAuth client ID'"
echo "  2. Configure consent screen if needed"
echo "  3. Type: Web application"
echo "  4. Redirect URI: http://localhost:8000/api/v1/google/oauth/callback/"
echo "  5. Copy Client ID and Secret to .env file"
echo ""
echo "Setup complete!"
