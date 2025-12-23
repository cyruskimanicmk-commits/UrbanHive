"""
Media handling models for social publishing.
"""
import uuid
import hashlib
from django.db import models
from django.contrib.postgres.fields import JSONField
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from core.models.user import User


class MediaAsset(models.Model):
    """
    Encrypted media assets for social publishing jobs.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # File metadata
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField()
    mime_type = models.CharField(max_length=100)

    MEDIA_TYPE_CHOICES = [
        ('image', 'Image'),
        ('video', 'Video'),
        ('gif', 'GIF'),
        ('document', 'Document'),
    ]
    media_type = models.CharField(max_length=20, choices=MEDIA_TYPE_CHOICES)

    # Storage
    encrypted_file_path = models.CharField(max_length=500,
                                         help_text="Path to encrypted file in storage")
    encryption_key = models.CharField(max_length=255,
                                     help_text="Key used for encryption (stored securely)")
    encryption_iv = models.CharField(max_length=255,
                                    help_text="Initialization vector for encryption")

    # Integrity
    sha256_hash = models.CharField(max_length=64, unique=True,
                                  help_text="SHA256 hash of original file")

    # Metadata
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    duration = models.FloatField(null=True, blank=True, help_text="Video duration in seconds")

    # Compliance
    malware_scan_status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('clean', 'Clean'),
            ('infected', 'Infected'),
            ('error', 'Scan Error'),
        ],
        default='pending'
    )
    malware_scan_result = JSONField(default=dict,
                                   help_text="Detailed malware scan results")

    # Platform compliance
    platform_requirements = JSONField(default=dict,
                                     help_text="Platform-specific requirements check results")

    # Access control
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE,
                                   related_name='uploaded_media')
    is_approved = models.BooleanField(default=False,
                                     help_text="Approved for use in published jobs")

    # Timestamps
    uploaded_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(User, null=True, blank=True,
                                   on_delete=models.SET_NULL,
                                   related_name='approved_media')

    class Meta:
        ordering = ['-uploaded_at']
        indexes = [
            models.Index(fields=['media_type', 'is_approved']),
            models.Index(fields=['malware_scan_status']),
            models.Index(fields=['sha256_hash']),
        ]

    def __str__(self):
        return f"{self.media_type} - {self.original_filename}"

    @property
    def signed_url(self):
        """Generate a signed URL for temporary access."""
        # This would integrate with cloud storage signed URLs
        # For now, return the encrypted path
        return self.encrypted_file_path

    def calculate_hash(self, file_content):
        """Calculate SHA256 hash of file content."""
        return hashlib.sha256(file_content).hexdigest()

    def scan_for_malware(self):
        """Trigger malware scanning."""
        # This would integrate with a malware scanning service
        # For now, mark as clean for demo
        self.malware_scan_status = 'clean'
        self.malware_scan_result = {'status': 'simulated_clean'}
        self.save()

    def check_platform_compliance(self, platform):
        """Check if media meets platform requirements."""
        requirements = {
            'x': {'max_size': 5*1024*1024, 'allowed_types': ['image/jpeg', 'image/png', 'image/gif']},
            'facebook': {'max_size': 10*1024*1024, 'allowed_types': ['image/jpeg', 'image/png', 'video/mp4']},
            'instagram': {'max_size': 100*1024*1024, 'allowed_types': ['image/jpeg', 'image/png', 'video/mp4']},
            'tiktok': {'max_size': 287*1024*1024, 'allowed_types': ['video/mp4']},
            'linkedin': {'max_size': 200*1024*1024, 'allowed_types': ['image/jpeg', 'image/png', 'video/mp4']},
        }

        req = requirements.get(platform, {})
        compliance = {
            'size_ok': self.file_size <= req.get('max_size', float('inf')),
            'type_ok': self.mime_type in req.get('allowed_types', []),
            'platform': platform,
        }

        self.platform_requirements[platform] = compliance
        self.save()

        return compliance


class MediaTemplate(models.Model):
    """
    Reusable media templates for consistent branding.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True)

    TEMPLATE_TYPE_CHOICES = [
        ('overlay', 'Image Overlay'),
        ('frame', 'Video Frame'),
        ('watermark', 'Watermark'),
        ('filter', 'Filter Preset'),
    ]
    template_type = models.CharField(max_length=20, choices=TEMPLATE_TYPE_CHOICES)

    # Template assets
    template_assets = JSONField(default=list,
                               help_text="List of media assets used in template")

    # Configuration
    config = JSONField(default=dict,
                      help_text="Template configuration parameters")

    # Access control
    created_by = models.ForeignKey(User, on_delete=models.CASCADE,
                                  related_name='created_media_templates')
    is_public = models.BooleanField(default=False,
                                   help_text="Available to all users")

    # Metadata
    usage_count = models.PositiveIntegerField(default=0)
    last_used_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-usage_count', '-created_at']

    def __str__(self):
        return self.name

    def apply_to_asset(self, media_asset):
        """Apply template to a media asset."""
        # This would implement template application logic
        # For now, just increment usage
        self.usage_count += 1
        self.last_used_at = timezone.now()
        self.save()

        return media_asset  # Return modified asset


class MediaProcessingJob(models.Model):
    """
    Background jobs for media processing operations.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    media_asset = models.ForeignKey(MediaAsset, on_delete=models.CASCADE,
                                   related_name='processing_jobs')

    OPERATION_CHOICES = [
        ('encrypt', 'Encryption'),
        ('decrypt', 'Decryption'),
        ('resize', 'Resize'),
        ('compress', 'Compress'),
        ('watermark', 'Add Watermark'),
        ('scan', 'Malware Scan'),
        ('compliance_check', 'Compliance Check'),
    ]
    operation = models.CharField(max_length=20, choices=OPERATION_CHOICES)

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Processing details
    parameters = JSONField(default=dict,
                          help_text="Operation-specific parameters")
    result = JSONField(default=dict,
                      help_text="Operation result data")

    # Error handling
    error_message = models.TextField(blank=True)
    retry_count = models.IntegerField(default=0)

    # Timing
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['media_asset', 'status']),
            models.Index(fields=['operation', 'status']),
        ]

    def __str__(self):
        return f"{self.operation} for {self.media_asset.original_filename}"

    def start_processing(self):
        """Mark job as started."""
        self.status = 'processing'
        self.started_at = timezone.now()
        self.save()

    def complete_processing(self, result=None):
        """Mark job as completed."""
        self.status = 'completed'
        self.completed_at = timezone.now()
        if result:
            self.result = result
        self.save()

    def fail_processing(self, error_message):
        """Mark job as failed."""
        self.status = 'failed'
        self.error_message = error_message
        self.completed_at = timezone.now()
        self.save()
