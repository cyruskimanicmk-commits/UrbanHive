"""
Media handling service for encryption, scanning, and secure access.
"""
import os
import uuid
import hashlib
import logging
from typing import Dict, Optional, Tuple
from datetime import datetime, timedelta
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives import hashes, padding
    from cryptography.hazmat.backends import default_backend
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    CRYPTOGRAPHY_AVAILABLE = True
except ImportError:
    CRYPTOGRAPHY_AVAILABLE = False
    Cipher = None
    algorithms = None
    modes = None
    hashes = None
    padding = None
    default_backend = None
    PBKDF2HMAC = None
from ..models.media import MediaAsset, MediaProcessingJob

logger = logging.getLogger(__name__)


class MediaHandlerService:
    """
    Service for handling media assets with encryption, scanning, and secure access.
    """

    # Encryption settings
    ENCRYPTION_ALGORITHM = 'AES'
    KEY_SIZE = 32  # 256-bit
    BLOCK_SIZE = 16
    KDF_ITERATIONS = 100000

    # Signed URL settings
    SIGNED_URL_EXPIRY = 3600  # 1 hour
    SIGNATURE_ALGORITHM = 'SHA256'

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def process_upload(self, file_content: bytes, filename: str,
                      uploader_user, channel: str = None) -> Dict:
        """
        Process a media upload: scan, encrypt, store, and create asset record.
        Returns processing results.
        """
        results = {
            'success': False,
            'asset_id': None,
            'warnings': [],
            'errors': [],
            'processing_jobs': []
        }

        try:
            # Step 1: Initial validation
            validation_result = self._validate_upload(file_content, filename)
            if not validation_result['valid']:
                results['errors'].extend(validation_result['errors'])
                return results

            # Step 2: Malware scanning
            scan_result = self._scan_for_malware(file_content, filename)
            if scan_result['status'] == 'infected':
                results['errors'].append('File failed malware scan')
                return results

            # Step 3: Extract metadata
            metadata = self._extract_metadata(file_content, filename)

            # Step 4: Generate encryption keys
            encryption_key, salt = self._generate_encryption_key()

            # Step 5: Encrypt and store file
            encrypted_path, iv = self._encrypt_and_store(file_content, filename, encryption_key)

            # Step 6: Create MediaAsset record
            asset = MediaAsset.objects.create(
                original_filename=filename,
                file_size=len(file_content),
                mime_type=metadata.get('mime_type', 'application/octet-stream'),
                media_type=metadata.get('media_type', 'document'),
                encrypted_file_path=encrypted_path,
                encryption_key=encryption_key.hex(),
                encryption_iv=iv.hex(),
                sha256_hash=self._calculate_sha256(file_content),
                width=metadata.get('width'),
                height=metadata.get('height'),
                duration=metadata.get('duration'),
                malware_scan_status=scan_result['status'],
                malware_scan_result=scan_result,
                uploaded_by=uploader_user,
            )

            # Step 7: Platform compliance check (if channel specified)
            if channel:
                compliance_result = asset.check_platform_compliance(channel)
                if not compliance_result.get('size_ok', True):
                    results['warnings'].append(f'File size may exceed {channel} limits')

            # Step 8: Create processing jobs for additional tasks
            processing_jobs = self._create_processing_jobs(asset)
            results['processing_jobs'] = [job.id for job in processing_jobs]

            results['success'] = True
            results['asset_id'] = str(asset.id)

        except Exception as e:
            self.logger.error(f"Media upload processing failed: {str(e)}")
            results['errors'].append(f'Processing failed: {str(e)}')

        return results

    def generate_signed_url(self, asset: MediaAsset, expiry_seconds: int = None) -> str:
        """
        Generate a signed URL for secure access to encrypted media.
        """
        if expiry_seconds is None:
            expiry_seconds = self.SIGNED_URL_EXPIRY

        expiry_time = datetime.utcnow() + timedelta(seconds=expiry_seconds)
        expiry_timestamp = int(expiry_time.timestamp())

        # Create URL path
        url_path = f"/media/access/{asset.id}"

        # Create signature
        signature_data = f"{url_path}:{expiry_timestamp}:{asset.sha256_hash}"
        signature = self._generate_signature(signature_data)

        # Build signed URL
        base_url = "https://api.urbanhive.com"  # Would be configurable
        signed_url = f"{base_url}{url_path}?expiry={expiry_timestamp}&signature={signature}"

        return signed_url

    def decrypt_and_serve(self, asset: MediaAsset, signature: str,
                         expiry_timestamp: int) -> Optional[bytes]:
        """
        Decrypt and return media content if signature is valid.
        """
        # Verify signature
        if not self._verify_signature(asset, signature, expiry_timestamp):
            return None

        # Check expiry
        current_time = datetime.utcnow().timestamp()
        if current_time > expiry_timestamp:
            return None

        # Decrypt file
        try:
            encrypted_content = self._read_encrypted_file(asset.encrypted_file_path)
            decrypted_content = self._decrypt_content(
                encrypted_content,
                bytes.fromhex(asset.encryption_key),
                bytes.fromhex(asset.encryption_iv)
            )
            return decrypted_content
        except Exception as e:
            self.logger.error(f"Decryption failed for asset {asset.id}: {str(e)}")
            return None

    def _validate_upload(self, file_content: bytes, filename: str) -> Dict:
        """Validate uploaded file."""
        result = {'valid': True, 'errors': []}

        # Check file size (100MB limit)
        if len(file_content) > 100 * 1024 * 1024:
            result['valid'] = False
            result['errors'].append('File too large (max 100MB)')

        # Check filename
        if not filename or len(filename) > 255:
            result['valid'] = False
            result['errors'].append('Invalid filename')

        # Check for dangerous extensions
        dangerous_extensions = ['.exe', '.bat', '.cmd', '.scr', '.pif', '.com']
        file_ext = os.path.splitext(filename)[1].lower()
        if file_ext in dangerous_extensions:
            result['valid'] = False
            result['errors'].append('Dangerous file extension not allowed')

        return result

    def _scan_for_malware(self, file_content: bytes, filename: str) -> Dict:
        """Scan file for malware."""
        # In real implementation, would integrate with antivirus service
        # For now, mock scanning

        result = {
            'status': 'clean',
            'scanned_at': datetime.utcnow().isoformat(),
            'scanner_version': '1.0.0',
            'threats_found': []
        }

        # Simple signature checks
        if b'X5O!P%@AP[4\\PZX54(P^)7CC)7}$' in file_content:
            result['status'] = 'infected'
            result['threats_found'].append({
                'name': 'EICAR_TEST',
                'type': 'test_virus',
                'severity': 'low'
            })

        return result

    def _extract_metadata(self, file_content: bytes, filename: str) -> Dict:
        """Extract metadata from media file."""
        metadata = {}

        # Basic file info
        metadata['file_size'] = len(file_content)
        metadata['filename'] = filename

        # MIME type detection
        metadata['mime_type'] = self._detect_mime_type(file_content, filename)

        # Media type classification
        metadata['media_type'] = self._classify_media_type(metadata['mime_type'])

        # Advanced metadata extraction (placeholder)
        if metadata['media_type'] == 'image':
            img_metadata = self._extract_image_metadata(file_content)
            metadata.update(img_metadata)
        elif metadata['media_type'] == 'video':
            vid_metadata = self._extract_video_metadata(file_content)
            metadata.update(vid_metadata)

        return metadata

    def _detect_mime_type(self, file_content: bytes, filename: str) -> str:
        """Detect MIME type from file content and extension."""
        # Simple magic number detection
        if file_content.startswith(b'\xff\xd8\xff'):
            return 'image/jpeg'
        elif file_content.startswith(b'\x89PNG\r\n\x1a\n'):
            return 'image/png'
        elif file_content.startswith(b'GIF87a') or file_content.startswith(b'GIF89a'):
            return 'image/gif'
        elif file_content.startswith(b'\x00\x00\x00 ftyp'):
            return 'video/mp4'

        # Fallback to extension-based detection
        ext = os.path.splitext(filename)[1].lower()
        ext_map = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.mp4': 'video/mp4',
            '.mov': 'video/quicktime',
        }

        return ext_map.get(ext, 'application/octet-stream')

    def _classify_media_type(self, mime_type: str) -> str:
        """Classify media type from MIME type."""
        if mime_type.startswith('image/'):
            return 'image'
        elif mime_type.startswith('video/'):
            return 'video'
        elif mime_type.startswith('audio/'):
            return 'audio'
        else:
            return 'document'

    def _extract_image_metadata(self, file_content: bytes) -> Dict:
        """Extract image metadata (placeholder)."""
        # In real implementation, would use PIL/Pillow
        return {
            'width': 1920,  # Mock values
            'height': 1080,
            'color_space': 'RGB'
        }

    def _extract_video_metadata(self, file_content: bytes) -> Dict:
        """Extract video metadata (placeholder)."""
        # In real implementation, would use ffmpeg or similar
        return {
            'width': 1920,
            'height': 1080,
            'duration': 30.5,
            'frame_rate': 30,
            'codec': 'h264'
        }

    def _generate_encryption_key(self) -> Tuple[bytes, bytes]:
        """Generate encryption key and salt."""
        salt = os.urandom(16)
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=self.KEY_SIZE,
            salt=salt,
            iterations=self.KDF_ITERATIONS,
            backend=default_backend()
        )

        # Use a master key (would be from secure config)
        master_key = b'mock_master_key_for_development_only'
        key = kdf.derive(master_key)

        return key, salt

    def _encrypt_and_store(self, file_content: bytes, filename: str,
                          encryption_key: bytes) -> Tuple[str, bytes]:
        """Encrypt file content and store it."""
        # Generate initialization vector
        iv = os.urandom(self.BLOCK_SIZE)

        # Encrypt content
        encrypted_content = self._encrypt_content(file_content, encryption_key, iv)

        # Generate unique filename
        file_id = str(uuid.uuid4())
        encrypted_filename = f"encrypted_{file_id}_{filename}"

        # Store encrypted file
        file_path = f"media/encrypted/{encrypted_filename}"
        default_storage.save(file_path, ContentFile(encrypted_content))

        return file_path, iv

    def _encrypt_content(self, content: bytes, key: bytes, iv: bytes) -> bytes:
        """Encrypt content using AES-CBC."""
        # Pad content
        padder = padding.PKCS7(algorithms.AES.block_size).padder()
        padded_content = padder.update(content) + padder.finalize()

        # Encrypt
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        encrypted_content = encryptor.update(padded_content) + encryptor.finalize()

        return encrypted_content

    def _decrypt_content(self, encrypted_content: bytes, key: bytes, iv: bytes) -> bytes:
        """Decrypt content using AES-CBC."""
        # Decrypt
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        padded_content = decryptor.update(encrypted_content) + decryptor.finalize()

        # Unpad
        unpadder = padding.PKCS7(algorithms.AES.block_size).unpadder()
        content = unpadder.update(padded_content) + unpadder.finalize()

        return content

    def _read_encrypted_file(self, file_path: str) -> bytes:
        """Read encrypted file from storage."""
        try:
            with default_storage.open(file_path, 'rb') as f:
                return f.read()
        except Exception as e:
            raise Exception(f"Failed to read encrypted file: {str(e)}")

    def _calculate_sha256(self, content: bytes) -> str:
        """Calculate SHA256 hash of content."""
        return hashlib.sha256(content).hexdigest()

    def _generate_signature(self, data: str) -> str:
        """Generate HMAC signature for signed URLs."""
        # In real implementation, would use server secret key
        import hmac
        secret_key = b'mock_secret_key_for_signed_urls'
        signature = hmac.new(secret_key, data.encode(), hashlib.sha256).hexdigest()
        return signature

    def _verify_signature(self, asset: MediaAsset, signature: str,
                         expiry_timestamp: int) -> bool:
        """Verify signed URL signature."""
        url_path = f"/media/access/{asset.id}"
        expected_data = f"{url_path}:{expiry_timestamp}:{asset.sha256_hash}"
        expected_signature = self._generate_signature(expected_data)

        return hmac.compare_digest(signature, expected_signature)

    def _create_processing_jobs(self, asset: MediaAsset) -> list:
        """Create background processing jobs for the asset."""
        jobs = []

        # Create job for additional malware scanning if needed
        if asset.malware_scan_status == 'pending':
            job = MediaProcessingJob.objects.create(
                media_asset=asset,
                operation='scan',
                parameters={'scan_type': 'deep'}
            )
            jobs.append(job)

        # Create job for thumbnail generation
        if asset.media_type == 'image':
            job = MediaProcessingJob.objects.create(
                media_asset=asset,
                operation='resize',
                parameters={'sizes': ['thumbnail', 'preview']}
            )
            jobs.append(job)

        # Create job for video transcoding if needed
        if asset.media_type == 'video':
            job = MediaProcessingJob.objects.create(
                media_asset=asset,
                operation='compress',
                parameters={'target_format': 'mp4', 'quality': 'high'}
            )
            jobs.append(job)

        return jobs

    def get_asset_info(self, asset_id: str) -> Optional[Dict]:
        """Get public information about a media asset."""
        try:
            asset = MediaAsset.objects.get(id=asset_id, is_approved=True)
            return {
                'id': str(asset.id),
                'filename': asset.original_filename,
                'media_type': asset.media_type,
                'mime_type': asset.mime_type,
                'file_size': asset.file_size,
                'width': asset.width,
                'height': asset.height,
                'duration': asset.duration,
                'uploaded_at': asset.uploaded_at.isoformat(),
                'signed_url': self.generate_signed_url(asset)
            }
        except MediaAsset.DoesNotExist:
            return None

    def delete_asset(self, asset: MediaAsset) -> bool:
        """Securely delete a media asset."""
        try:
            # Delete encrypted file
            if default_storage.exists(asset.encrypted_file_path):
                default_storage.delete(asset.encrypted_file_path)

            # Delete database record
            asset.delete()

            return True
        except Exception as e:
            self.logger.error(f"Failed to delete asset {asset.id}: {str(e)}")
            return False

    def quarantine_asset(self, asset: MediaAsset, reason: str) -> bool:
        """Quarantine a suspicious media asset."""
        try:
            asset.is_approved = False
            asset.malware_scan_result['quarantined'] = True
            asset.malware_scan_result['quarantine_reason'] = reason
            asset.save()

            # Move to quarantine storage (placeholder)
            # In real implementation, would move file to quarantine location

            return True
        except Exception as e:
            self.logger.error(f"Failed to quarantine asset {asset.id}: {str(e)}")
            return False
