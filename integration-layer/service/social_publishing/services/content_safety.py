"""
Content safety and compliance checking service.
Validates content for prohibited claims, links, templates, and media compliance.
"""
import re
import logging
from typing import Dict, List, Tuple, Optional
from urllib.parse import urlparse
from django.core.files.base import ContentFile
from ..models.social_job import SocialJob
from ..models.media import MediaAsset

logger = logging.getLogger(__name__)


class ContentSafetyService:
    """
    Service for validating content safety and compliance.
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def validate_content(self, social_job: SocialJob) -> Dict:
        """
        Comprehensive content validation.
        Returns validation results with issues and recommendations.
        """
        results = {
            'is_safe': True,
            'issues': [],
            'warnings': [],
            'recommendations': [],
            'score': 100  # Start with perfect score
        }

        # Text content checks
        text_results = self._validate_text_content(social_job)
        results = self._merge_validation_results(results, text_results)

        # Link validation
        link_results = self._validate_links(social_job)
        results = self._merge_validation_results(results, link_results)

        # Media validation
        media_results = self._validate_media_attachments(social_job)
        results = self._merge_validation_results(results, media_results)

        # Template compliance
        template_results = self._validate_templates(social_job)
        results = self._merge_validation_results(results, template_results)

        # Business rules compliance
        business_results = self._validate_business_rules(social_job)
        results = self._merge_validation_results(results, business_results)

        # Calculate overall safety score
        results['score'] = max(0, results['score'])

        return results

    def _merge_validation_results(self, base: Dict, additional: Dict) -> Dict:
        """Merge validation results."""
        merged = base.copy()

        merged['is_safe'] = merged['is_safe'] and additional.get('is_safe', True)
        merged['issues'].extend(additional.get('issues', []))
        merged['warnings'].extend(additional.get('warnings', []))
        merged['recommendations'].extend(additional.get('recommendations', []))

        # Reduce score based on issues
        score_penalty = len(additional.get('issues', [])) * 20 + len(additional.get('warnings', [])) * 5
        merged['score'] = max(0, merged['score'] - score_penalty)

        return merged

    def _validate_text_content(self, social_job: SocialJob) -> Dict:
        """Validate text content for safety and compliance."""
        results = {'is_safe': True, 'issues': [], 'warnings': [], 'recommendations': []}

        content = social_job.content or ""
        hashtags = social_job.hashtags or ""
        mentions = social_job.mentions or ""

        # Prohibited claims detection
        prohibited_patterns = self._get_prohibited_claims_patterns()
        for pattern_name, pattern in prohibited_patterns.items():
            if re.search(pattern, content, re.IGNORECASE):
                results['issues'].append({
                    'type': 'prohibited_claim',
                    'severity': 'high',
                    'field': 'content',
                    'description': f'Prohibited claim detected: {pattern_name}',
                    'pattern': pattern
                })
                results['is_safe'] = False

        # Sensitive topic detection
        sensitive_topics = self._get_sensitive_topics()
        for topic in sensitive_topics:
            if topic.lower() in content.lower():
                results['warnings'].append({
                    'type': 'sensitive_topic',
                    'severity': 'medium',
                    'field': 'content',
                    'description': f'Sensitive topic detected: {topic}',
                    'topic': topic
                })

        # Contact information detection
        contact_patterns = self._get_contact_info_patterns()
        for pattern_name, pattern in contact_patterns.items():
            matches = re.findall(pattern, content)
            if matches:
                results['issues'].append({
                    'type': 'contact_information',
                    'severity': 'high',
                    'field': 'content',
                    'description': f'Contact information detected: {pattern_name}',
                    'matches': matches[:3]  # Limit examples
                })
                results['is_safe'] = False

        # Formatting and length checks
        if len(content) > 280 and social_job.channel == 'x':
            results['warnings'].append({
                'type': 'length_warning',
                'severity': 'low',
                'field': 'content',
                'description': 'Content exceeds Twitter character limit',
                'current_length': len(content),
                'limit': 280
            })

        # Hashtag validation
        hashtag_count = hashtags.count('#')
        if hashtag_count > 10:
            results['warnings'].append({
                'type': 'excessive_hashtags',
                'severity': 'medium',
                'field': 'hashtags',
                'description': 'Too many hashtags may appear spammy',
                'count': hashtag_count
            })

        # Mention validation
        mention_count = mentions.count('@')
        if mention_count > 5:
            results['warnings'].append({
                'type': 'excessive_mentions',
                'severity': 'medium',
                'field': 'mentions',
                'description': 'Too many mentions may appear spammy',
                'count': mention_count
            })

        return results

    def _validate_links(self, social_job: SocialJob) -> Dict:
        """Validate links for safety and compliance."""
        results = {'is_safe': True, 'issues': [], 'warnings': [], 'recommendations': []}

        for link in social_job.links:
            url = link.get('url', '')
            display_text = link.get('display_text', '')

            # URL format validation
            if not url.startswith(('http://', 'https://')):
                results['issues'].append({
                    'type': 'invalid_url_format',
                    'severity': 'medium',
                    'field': 'links',
                    'description': f'Invalid URL format: {url}',
                    'url': url
                })
                results['is_safe'] = False
                continue

            # URL shortener detection
            if self._is_url_shortener(url):
                results['warnings'].append({
                    'type': 'url_shortener',
                    'severity': 'medium',
                    'field': 'links',
                    'description': 'URL shortener detected - may hide destination',
                    'url': url
                })

            # Domain risk assessment
            domain_risk = self._assess_domain_risk(url)
            if domain_risk['level'] == 'high':
                results['issues'].append({
                    'type': 'high_risk_domain',
                    'severity': 'high',
                    'field': 'links',
                    'description': f'High-risk domain: {domain_risk["domain"]}',
                    'domain': domain_risk['domain'],
                    'reason': domain_risk['reason']
                })
                results['is_safe'] = False
            elif domain_risk['level'] == 'medium':
                results['warnings'].append({
                    'type': 'medium_risk_domain',
                    'severity': 'low',
                    'field': 'links',
                    'description': f'Medium-risk domain: {domain_risk["domain"]}',
                    'domain': domain_risk['domain']
                })

            # Link scanning (placeholder for malware/virus scanning)
            scan_result = self._scan_link(url)
            if scan_result['status'] == 'suspicious':
                results['issues'].append({
                    'type': 'suspicious_link',
                    'severity': 'high',
                    'field': 'links',
                    'description': 'Link flagged as suspicious',
                    'url': url,
                    'scan_result': scan_result
                })
                results['is_safe'] = False

        return results

    def _validate_media_attachments(self, social_job: SocialJob) -> Dict:
        """Validate media attachments for compliance."""
        results = {'is_safe': True, 'issues': [], 'warnings': [], 'recommendations': []}

        for media in social_job.media_attachments:
            media_type = media.get('type', '')
            filename = media.get('filename', '')
            size = media.get('size', 0)

            # File type validation
            allowed_types = self._get_allowed_media_types(social_job.channel)
            if media_type not in allowed_types:
                results['issues'].append({
                    'type': 'unsupported_media_type',
                    'severity': 'high',
                    'field': 'media_attachments',
                    'description': f'Unsupported media type for {social_job.channel}: {media_type}',
                    'media_type': media_type,
                    'allowed_types': allowed_types
                })
                results['is_safe'] = False

            # File size validation
            max_size = self._get_max_file_size(social_job.channel, media_type)
            if size > max_size:
                results['issues'].append({
                    'type': 'file_too_large',
                    'severity': 'medium',
                    'field': 'media_attachments',
                    'description': f'File size exceeds platform limit: {size} > {max_size}',
                    'size': size,
                    'max_size': max_size
                })
                results['is_safe'] = False

            # Malware scanning (placeholder)
            if not media.get('scanned', False):
                results['warnings'].append({
                    'type': 'unscanned_media',
                    'severity': 'medium',
                    'field': 'media_attachments',
                    'description': 'Media has not been scanned for malware',
                    'filename': filename
                })

            # Content validation (aspect ratio, etc.)
            content_check = self._validate_media_content(media, social_job.channel)
            if not content_check['valid']:
                results['issues'].append({
                    'type': 'invalid_media_content',
                    'severity': 'medium',
                    'field': 'media_attachments',
                    'description': content_check['message'],
                    'issues': content_check['issues']
                })

        return results

    def _validate_templates(self, social_job: SocialJob) -> Dict:
        """Validate template compliance."""
        results = {'is_safe': True, 'issues': [], 'warnings': [], 'recommendations': []}

        # Template validation would check against predefined templates
        # For now, placeholder implementation

        # Check for disclaimer requirements
        if social_job.post_type in ['ad', 'boost']:
            if not self._has_required_disclaimer(social_job):
                results['issues'].append({
                    'type': 'missing_disclaimer',
                    'severity': 'high',
                    'field': 'content',
                    'description': 'Paid content requires advertising disclaimer',
                    'required_disclaimer': 'Ad'  # Would be configurable
                })
                results['is_safe'] = False

        return results

    def _validate_business_rules(self, social_job: SocialJob) -> Dict:
        """Validate business rule compliance."""
        results = {'is_safe': True, 'issues': [], 'warnings': [], 'recommendations': []}

        # Must have business anchor
        if not social_job.business_anchor_id:
            results['issues'].append({
                'type': 'unanchored_content',
                'severity': 'high',
                'field': 'business_anchor',
                'description': 'Content must be anchored to a business object'
            })
            results['is_safe'] = False

        # Validate anchor type
        valid_anchor_types = ['listing', 'project', 'event', 'campaign']
        if social_job.business_anchor_type not in valid_anchor_types:
            results['issues'].append({
                'type': 'invalid_anchor_type',
                'severity': 'medium',
                'field': 'business_anchor_type',
                'description': f'Invalid anchor type: {social_job.business_anchor_type}',
                'valid_types': valid_anchor_types
            })
            results['is_safe'] = False

        return results

    def _get_prohibited_claims_patterns(self) -> Dict[str, str]:
        """Get regex patterns for prohibited claims."""
        return {
            'guaranteed_results': r'\bguaranteed?\b.*\bresults?\b',
            '100_percent_effective': r'\b100%\b.*\beffective\b',
            'no_risk': r'\bno\b.*\brisk\b',
            'money_back_guarantee': r'\bmoney\b.*\bback\b.*\bguarantee\b',
            'limited_time_only': r'\blimited\b.*\btime\b.*\bonly\b',
            'act_now': r'\bact\b.*\bnow\b',
            'breakthrough': r'\bbreakthrough\b',
            'revolutionary': r'\brevolutionary\b',
            'miracle': r'\bmiracle\b',
        }

    def _get_sensitive_topics(self) -> List[str]:
        """Get list of sensitive topics."""
        return [
            'politics', 'political', 'election', 'candidate', 'party',
            'religion', 'religious', 'faith', 'god', 'church', 'mosque',
            'health', 'medical', 'disease', 'cancer', 'treatment',
            'finance', 'investment', 'crypto', 'cryptocurrency', 'nft',
            'gambling', 'casino', 'betting', 'lottery',
            'alcohol', 'beer', 'wine', 'liquor',
            'tobacco', 'cigarette', 'smoking', 'vape',
            'weapons', 'gun', 'firearm', 'ammunition',
            'military', 'army', 'navy', 'war', 'combat',
        ]

    def _get_contact_info_patterns(self) -> Dict[str, str]:
        """Get regex patterns for contact information."""
        return {
            'phone_numbers': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            'email_addresses': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'physical_addresses': r'\b\d+\s+[A-Za-z0-9\s,.-]+\b(?:\d{5})?\b',
        }

    def _is_url_shortener(self, url: str) -> bool:
        """Check if URL is from a known shortener service."""
        shortener_domains = {
            'bit.ly', 'tinyurl.com', 'goo.gl', 't.co', 'ow.ly',
            'is.gd', 'cli.gs', 'pic.gd', 'dwarfurl.com', 'uram.im',
            'safe.mn', 'qqc.co', 'twitthis.com', 'kl.am', 'wp.me',
        }

        try:
            domain = urlparse(url).netloc.lower()
            return domain in shortener_domains
        except:
            return False

    def _assess_domain_risk(self, url: str) -> Dict:
        """Assess risk level of a domain."""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()

            # High risk domains
            high_risk = {'bit.ly', 'tinyurl.com', 'goo.gl'}
            if domain in high_risk:
                return {
                    'level': 'high',
                    'domain': domain,
                    'reason': 'Known URL shortener service'
                }

            # Medium risk patterns
            if re.match(r'.*\.(tk|ml|ga|cf|gq|men|click|link)$', domain):
                return {
                    'level': 'medium',
                    'domain': domain,
                    'reason': 'Suspicious TLD'
                }

            # IP addresses
            if re.match(r'^\d+\.\d+\.\d+\.\d+', domain):
                return {
                    'level': 'high',
                    'domain': domain,
                    'reason': 'IP address instead of domain'
                }

            return {'level': 'low', 'domain': domain}

        except Exception as e:
            return {
                'level': 'high',
                'domain': url,
                'reason': f'URL parsing error: {str(e)}'
            }

    def _scan_link(self, url: str) -> Dict:
        """Scan link for malware/phishing (placeholder)."""
        # In real implementation, would integrate with URL scanning service
        # For now, return mock result
        return {
            'status': 'clean',
            'scanned_at': '2024-01-01T00:00:00Z',
            'threat_level': 'low'
        }

    def _get_allowed_media_types(self, channel: str) -> List[str]:
        """Get allowed media types for a channel."""
        type_map = {
            'x': ['image/jpeg', 'image/png', 'image/gif', 'video/mp4'],
            'facebook': ['image/jpeg', 'image/png', 'video/mp4'],
            'instagram': ['image/jpeg', 'image/png', 'video/mp4'],
            'tiktok': ['video/mp4'],
            'linkedin': ['image/jpeg', 'image/png', 'video/mp4'],
        }
        return type_map.get(channel, [])

    def _get_max_file_size(self, channel: str, media_type: str) -> int:
        """Get maximum file size for channel and media type."""
        # Sizes in bytes
        size_map = {
            'x': {
                'image': 5 * 1024 * 1024,      # 5MB
                'video': 512 * 1024 * 1024,    # 512MB
                'gif': 15 * 1024 * 1024,       # 15MB
            },
            'facebook': {
                'image': 10 * 1024 * 1024,     # 10MB
                'video': 1024 * 1024 * 1024,   # 1GB
            },
            'instagram': {
                'image': 8 * 1024 * 1024,      # 8MB
                'video': 100 * 1024 * 1024,    # 100MB
            },
            'tiktok': {
                'video': 287 * 1024 * 1024,    # 287MB
            },
            'linkedin': {
                'image': 8 * 1024 * 1024,      # 8MB
                'video': 200 * 1024 * 1024,    # 200MB
            },
        }

        channel_sizes = size_map.get(channel, {})
        media_category = 'video' if 'video' in media_type else 'image' if 'image' in media_type else 'image'

        return channel_sizes.get(media_category, 10 * 1024 * 1024)  # Default 10MB

    def _validate_media_content(self, media: Dict, channel: str) -> Dict:
        """Validate media content properties."""
        # Placeholder for aspect ratio, resolution, etc. checks
        result = {'valid': True, 'issues': [], 'message': 'Media content is valid'}

        # Aspect ratio checks
        width = media.get('width', 0)
        height = media.get('height', 0)

        if width and height:
            ratio = width / height

            # Platform-specific ratio requirements
            if channel == 'instagram':
                if not (0.8 <= ratio <= 1.91):
                    result['valid'] = False
                    result['issues'].append(f'Instagram requires aspect ratio between 0.8 and 1.91, got {ratio:.2f}')
            elif channel == 'tiktok':
                if not (0.5 <= ratio <= 2.0):
                    result['valid'] = False
                    result['issues'].append(f'TikTok recommends aspect ratio between 0.5 and 2.0, got {ratio:.2f}')

        if result['issues']:
            result['message'] = f'Media validation failed: {"; ".join(result["issues"])}'

        return result

    def _has_required_disclaimer(self, social_job: SocialJob) -> bool:
        """Check if content has required advertising disclaimer."""
        content = (social_job.content or "").lower()

        # Check for common disclaimer patterns
        disclaimer_patterns = [
            r'\bad\b',
            r'\bsponsored\b',
            r'\bpaid\b.*\bad\b',
            r'\badvertisement\b',
        ]

        return any(re.search(pattern, content) for pattern in disclaimer_patterns)

    def scan_media_file(self, file_content: bytes, filename: str) -> Dict:
        """
        Scan uploaded media file for malware and content issues.
        Returns scan results.
        """
        results = {
            'clean': True,
            'threats': [],
            'warnings': [],
            'metadata': {}
        }

        # File signature checks
        if self._has_malicious_signature(file_content):
            results['clean'] = False
            results['threats'].append({
                'type': 'malicious_signature',
                'severity': 'high',
                'description': 'File contains malicious signature'
            })

        # File size validation
        if len(file_content) == 0:
            results['clean'] = False
            results['threats'].append({
                'type': 'empty_file',
                'severity': 'medium',
                'description': 'File is empty'
            })

        # Extract metadata (would use proper libraries in real implementation)
        results['metadata'] = self._extract_media_metadata(file_content, filename)

        return results

    def _has_malicious_signature(self, file_content: bytes) -> bool:
        """Check for malicious file signatures."""
        # Placeholder - real implementation would check file headers
        malicious_signatures = [
            b'X5O!P%@AP[4\\PZX54(P^)7CC)7}$',  # EICAR test virus
            b'<script',  # Potential XSS in images
        ]

        content_start = file_content[:100].lower()  # Check first 100 bytes

        for sig in malicious_signatures:
            if sig.lower() in content_start:
                return True

        return False

    def _extract_media_metadata(self, file_content: bytes, filename: str) -> Dict:
        """Extract metadata from media file."""
        # Placeholder - real implementation would use PIL, ffmpeg, etc.
        return {
            'filename': filename,
            'size': len(file_content),
            'estimated_type': self._guess_file_type(filename),
        }

    def _guess_file_type(self, filename: str) -> str:
        """Guess file type from extension."""
        ext = filename.lower().split('.')[-1]
        type_map = {
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'png': 'image/png',
            'gif': 'image/gif',
            'mp4': 'video/mp4',
            'mov': 'video/quicktime',
        }
        return type_map.get(ext, 'unknown')
