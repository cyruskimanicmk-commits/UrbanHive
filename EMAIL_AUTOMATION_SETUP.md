# Email Automation Setup Guide

This guide explains how to set up and use the email automation system for sending welcome emails to new leads.

## Overview

The email automation system uses:
- **Celery** for asynchronous task processing
- **SendGrid** for email delivery
- **Redis** as the message broker

When a new lead is created, a Celery task is automatically triggered to send a welcome email asynchronously.

## Prerequisites

1. **Redis Server**: Install and run Redis
   - Linux/Mac: `sudo apt-get install redis-server` or `brew install redis`
   - Windows: Download from https://redis.io/download or use WSL
   - Start Redis: `redis-server`

2. **SendGrid Account**: Sign up at https://sendgrid.com
   - Create an API key with "Mail Send" permissions
   - Verify your sender email address

## Installation

1. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment variables**:
   
   Add to your `.env` file:
   ```bash
   # Celery Configuration
   CELERY_BROKER_URL=redis://localhost:6379/0
   CELERY_RESULT_BACKEND=redis://localhost:6379/0
   
   # SendGrid Configuration
   SENDGRID_API_KEY=SG.your_api_key_here
   SENDGRID_FROM_EMAIL=noreply@yourdomain.com
   SENDGRID_FROM_NAME=Your Company Name
   ```

## Running Celery Worker

Start the Celery worker to process email tasks:

```bash
# From the project root directory
celery -A marketing_site worker --loglevel=info
```

For production, you may want to run Celery as a service or use a process manager like `supervisord`.

## Testing

### Test the Email Service

You can test the email service directly:

```python
from leads.services.email_service import get_email_service

email_service = get_email_service()
email_service.send_welcome_email(
    to_email="test@example.com",
    to_name="Test User",
    lead_id=1,
    company_name="Test Company"
)
```

### Test the Celery Task

```python
from leads.tasks import send_welcome_email_task

# Send email asynchronously
result = send_welcome_email_task.delay(lead_id=1)
print(result.get())  # Get the result
```

### Test with a New Lead

Create a new lead via Django admin or API, and the welcome email should be automatically sent:

```python
from leads.models import Lead

lead = Lead.objects.create(
    name="John Doe",
    email="john@example.com",
    phone="+1234567890",
    lead_source="website"
)
# Welcome email will be sent automatically via signal
```

## Monitoring

### View Celery Logs

Check Celery worker logs for task execution:

```bash
# Logs will show:
# - Task started
# - Email sent successfully
# - Any errors encountered
```

### Monitor Redis

Check Redis queue status:

```bash
redis-cli
> KEYS celery*
> LLEN celery  # Check queue length
```

## Error Handling

The system includes comprehensive error handling:

1. **Missing SendGrid API Key**: Logs warning, skips email
2. **Invalid Email Address**: Task fails with error message
3. **SendGrid API Errors**: Task retries up to 3 times with exponential backoff
4. **Network Errors**: Logged and retried automatically

## Customization

### Customize Welcome Email Template

Edit `leads/services/email_service.py` and modify the `send_welcome_email` method's HTML/plain text content.

### Add More Email Types

1. Add new methods to `SendGridEmailService`
2. Create corresponding Celery tasks in `leads/tasks.py`
3. Trigger tasks via signals or API endpoints

### Disable Automatic Emails

To disable automatic welcome emails on lead creation, comment out the signal in `leads/signals.py`:

```python
# @receiver(post_save, sender=Lead)
# def send_welcome_email_on_lead_creation(...):
#     ...
```

## Production Deployment

1. **Use a proper message broker**: Consider RabbitMQ for production
2. **Set up Celery workers as services**: Use supervisor or systemd
3. **Monitor task queues**: Use Flower (`pip install flower`) to monitor Celery
4. **Set up alerts**: Monitor failed tasks and send notifications
5. **Rate limiting**: Implement rate limiting if sending many emails

## Flower (Celery Monitoring)

Install and run Flower for monitoring:

```bash
pip install flower
celery -A marketing_site flower
```

Access the web UI at http://localhost:5555

## Troubleshooting

### Email Not Sending

1. Check Celery worker is running
2. Verify Redis is running: `redis-cli ping`
3. Check SendGrid API key is correct
4. Verify sender email is verified in SendGrid
5. Check Celery worker logs for errors

### Tasks Not Processing

1. Ensure Redis is running and accessible
2. Check `CELERY_BROKER_URL` is correct
3. Verify Celery worker is running
4. Check for errors in worker logs

### Import Errors

If you see `ModuleNotFoundError: No module named 'celery'`:
- Run: `pip install -r requirements.txt`
- Make sure you're in the correct virtual environment

## Files Structure

```
marketing_site/
├── celery.py              # Celery app configuration
├── __init__.py            # Celery app import

leads/
├── services/
│   ├── __init__.py
│   └── email_service.py   # SendGrid email service
├── tasks.py               # Celery tasks
└── signals.py             # Django signals for auto-triggering
```

## API Reference

### `SendGridEmailService`

Main service class for sending emails.

**Methods:**
- `send_email()`: Generic email sending
- `send_welcome_email()`: Send welcome email to new lead

### Celery Tasks

- `send_welcome_email_task(lead_id)`: Send welcome email for a specific lead
- `send_welcome_email_batch_task(lead_ids)`: Send emails to multiple leads

## Environment Variables

See `ENV_VARIABLES.md` for complete list of environment variables.

Required for email automation:
- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`
- `SENDGRID_API_KEY`
- `SENDGRID_FROM_EMAIL`
- `SENDGRID_FROM_NAME`

