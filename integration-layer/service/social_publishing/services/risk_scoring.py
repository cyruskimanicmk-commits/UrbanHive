"""
Risk scoring engine for social publishing jobs.
Evaluates posts based on content, platform, targeting, and business rules.
"""
import re
import logging
from typing import Dict, List, Tuple, Optional
from urllib.parse import urlparse
from ..models.social_job import SocialJob

logger = logging.getLogger(__name__)


class RiskScoringEngine:
    """
    Engine for calculating risk scores and determining approval requirements.
    """

    # Risk multipliers by platform
    PLATFORM_RISK_MULTIPLIERS = {
        'x': 1.0,        # Twitter - baseline
        'facebook': 1.2, # Higher reach, more scrutiny
        'instagram': 1.1, # Visual content, brand focused
        'tiktok': 1.5,   # High engagement, youth audience
        'linkedin': 0.8, # Professional, lower risk
    }

    # Risk scores for post types
    POST_TYPE_RISK_SCORES = {
        'text': 5,
        'image': 10,
        'video': 15,
        'carousel': 12,
        'story': 8,
        'reel': 18,
        'ad': 30,      # Paid advertising higher risk
        'boost': 25,   # Post boosting higher risk
    }

    # Risk keywords and phrases
    HIGH_RISK_KEYWORDS = [
        'guaranteed', '100% success', 'limited time', 'act now',
        'exclusive offer', 'best price', 'lowest price', 'free',
        'no obligation', 'risk-free', 'money back', 'instant results',
        'breakthrough', 'revolutionary', 'miracle', 'secret',
        'banned', 'illegal', 'underground', 'hack', 'exploit',
        'emergency', 'crisis', 'urgent', 'warning', 'danger',
    ]

    MEDIUM_RISK_KEYWORDS = [
        'best', 'top', 'leading', 'premier', 'elite', 'premium',
        'luxury', 'exclusive', 'limited', 'rare', 'unique',
        'amazing', 'incredible', 'fantastic', 'outstanding',
        'save money', 'save time', 'easy way', 'simple solution',
    ]

    # Domain risk categories
    HIGH_RISK_DOMAINS = [
        'bit.ly', 'tinyurl.com', 'goo.gl', 't.co', 'ow.ly',
        'is.gd', 'cli.gs', 'pic.gd', 'dwarfurl.com', 'uram.im',
        'safe.mn', 'qqc.co', 'twitthis.com', 'kl.am', 'wp.me',
    ]

    SENSITIVE_TOPICS = [
        'politics', 'religion', 'health', 'finance', 'legal',
        'investment', 'crypto', 'nft', 'gambling', 'alcohol',
        'tobacco', 'pharmaceuticals', 'weapons', 'military',
    ]

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def calculate_risk_score(self, social_job: SocialJob) -> int:
        """
        Calculate comprehensive risk score for a social job.
        Returns score from 0-100.
        """
        score = 0

        # Platform risk
        score += self._calculate_platform_risk(social_job)

        # Content risk
        score += self._calculate_content_risk(social_job)

        # Media risk
        score += self._calculate_media_risk(social_job)

        # Link risk
        score += self._calculate_link_risk(social_job)

        # Business anchor risk
        score += self._calculate_business_anchor_risk(social_job)

        # Scheduling risk
        score += self._calculate_scheduling_risk(social_job)

        # Cap at 100
        return min(int(score), 100)

    def _calculate_platform_risk(self, social_job: SocialJob) -> float:
        """Calculate risk based on platform characteristics."""
        base_score = 10  # Base platform risk

        # Platform multiplier
        multiplier = self.PLATFORM_RISK_MULTIPLIERS.get(social_job.channel, 1.0)
        base_score *= multiplier

        # Post type risk
        post_type_score = self.POST_TYPE_RISK_SCORES.get(social_job.post_type, 10)
        base_score += post_type_score

        # Account targeting risk (placeholder - would check account history)
        # For now, assume some risk based on account handle length
        if len(social_job.target_account) < 3:
            base_score += 5  # Suspicious short handles

        return base_score

    def _calculate_content_risk(self, social_job: SocialJob) -> float:
        """Calculate risk based on content analysis."""
        score = 0
        content = social_job.content.lower()

        # Length-based risk
        content_length = len(social_job.content)
        if content_length > 1000:
            score += 10  # Very long posts more scrutinized
        elif content_length < 10:
            score += 15  # Very short posts suspicious

        # Hashtag analysis
        hashtag_count = social_job.hashtags.count('#') if social_job.hashtags else 0
        if hashtag_count > 10:
            score += 10  # Too many hashtags
        elif hashtag_count == 0:
            score += 5   # No hashtags unusual

        # Mention analysis
        mention_count = social_job.mentions.count('@') if social_job.mentions else 0
        if mention_count > 5:
            score += 8  # Too many mentions

        # Keyword analysis
        high_risk_matches = sum(1 for keyword in self.HIGH_RISK_KEYWORDS
                               if keyword.lower() in content)
        score += high_risk_matches * 8  # 8 points per high-risk keyword

        medium_risk_matches = sum(1 for keyword in self.MEDIUM_RISK_KEYWORDS
                                 if keyword.lower() in content)
        score += medium_risk_matches * 3  # 3 points per medium-risk keyword

        # Sensitive topic detection
        sensitive_matches = sum(1 for topic in self.SENSITIVE_TOPICS
                               if topic.lower() in content)
        score += sensitive_matches * 12  # High penalty for sensitive topics

        # Capitalization analysis (ALL CAPS is suspicious)
        uppercase_ratio = sum(1 for c in social_job.content if c.isupper()) / len(social_job.content)
        if uppercase_ratio > 0.5:
            score += 15  # Excessive caps

        # Question mark analysis (too many questions suspicious)
        question_count = social_job.content.count('?')
        if question_count > 3:
            score += 5

        # Exclamation mark analysis
        exclamation_count = social_job.content.count('!')
        if exclamation_count > 5:
            score += 8

        return score

    def _calculate_media_risk(self, social_job: SocialJob) -> float:
        """Calculate risk based on media attachments."""
        score = 0

        if not social_job.media_attachments:
            return score  # No media, no media risk

        media_count = len(social_job.media_attachments)

        # Multiple media items
        if media_count > 4:
            score += 10  # Too many attachments
        elif media_count > 1:
            score += 5   # Some penalty for multiple

        # Analyze each media item
        for media in social_job.media_attachments:
            media_type = media.get('type', '')

            # Video content higher risk
            if 'video' in media_type.lower():
                score += 8

            # Large files
            file_size = media.get('size', 0)
            if file_size > 50 * 1024 * 1024:  # 50MB
                score += 10

            # Suspicious filenames (would need malware scanning integration)
            filename = media.get('filename', '').lower()
            suspicious_extensions = ['.exe', '.bat', '.scr', '.pif', '.com']
            if any(filename.endswith(ext) for ext in suspicious_extensions):
                score += 50  # Extremely high risk

        return score

    def _calculate_link_risk(self, social_job: SocialJob) -> float:
        """Calculate risk based on links and URLs."""
        score = 0

        if not social_job.links:
            return score

        link_count = len(social_job.links)

        # Multiple links
        if link_count > 3:
            score += 15  # Too many links
        elif link_count > 1:
            score += 8   # Some penalty for multiple

        # Analyze each link
        for link in social_job.links:
            url = link.get('url', '').lower()

            try:
                parsed = urlparse(url)

                # Shortened URLs are higher risk
                if parsed.netloc in self.HIGH_RISK_DOMAINS:
                    score += 20

                # Non-HTTPS links
                if not url.startswith('https://'):
                    score += 10

                # Suspicious TLDs
                suspicious_tlds = ['.tk', '.ml', '.ga', '.cf', '.gq', '.men', '.click', '.link']
                if any(parsed.netloc.endswith(tld) for tld in suspicious_tlds):
                    score += 15

                # IP addresses instead of domains
                if re.match(r'^\d+\.\d+\.\d+\.\d+', parsed.netloc):
                    score += 12

            except Exception as e:
                # Malformed URL
                score += 10
                self.logger.warning(f"Malformed URL in social job {social_job.id}: {url}")

        return score

    def _calculate_business_anchor_risk(self, social_job: SocialJob) -> float:
        """Calculate risk based on business anchoring."""
        score = 0

        # Unanchored content is high risk
        if not social_job.business_anchor_id:
            score += 30
            return score

        # Different anchor types have different risk profiles
        anchor_type_risks = {
            'listing': 5,    # Property listings moderate risk
            'project': 8,    # Projects higher risk
            'event': 10,     # Events higher risk
            'campaign': 15,  # Marketing campaigns highest risk
        }

        base_risk = anchor_type_risks.get(social_job.business_anchor_type, 10)
        score += base_risk

        # Correlation IDs present reduce risk slightly
        if social_job.crm_correlation_id:
            score -= 2
        if social_job.analytics_correlation_id:
            score -= 2

        return max(score, 0)  # Don't go below 0

    def _calculate_scheduling_risk(self, social_job: SocialJob) -> float:
        """Calculate risk based on scheduling."""
        score = 0

        if not social_job.scheduled_at:
            # Immediate publishing higher risk
            score += 5
            return score

        # Check for unusual scheduling patterns
        # This would integrate with business rules about acceptable hours

        # Placeholder: off-hours publishing slightly higher risk
        # In real implementation, would check timezone and business hours
        score += 2

        return score

    def get_approval_requirements(self, risk_score: int) -> Dict:
        """
        Determine approval requirements based on risk score.
        Returns dict with approval type and required roles.
        """
        if risk_score <= 20:
            return {
                'type': 'single',
                'roles': ['ContentCreator', 'Reviewer'],
                'dual_required': False,
                'admin_required': False,
                'reason': 'Low risk content'
            }
        elif risk_score <= 50:
            return {
                'type': 'dual',
                'roles': ['Reviewer', 'Compliance'],
                'dual_required': True,
                'admin_required': False,
                'reason': 'Medium risk content requires dual approval'
            }
        elif risk_score <= 80:
            return {
                'type': 'admin',
                'roles': ['Compliance', 'Publisher'],
                'dual_required': True,
                'admin_required': True,
                'reason': 'High risk content requires admin approval'
            }
        else:  # risk_score > 80
            return {
                'type': 'admin_dual',
                'roles': ['Admin1', 'Admin2'],
                'dual_required': True,
                'admin_required': True,
                'reason': 'Critical risk content requires dual admin approval'
            }

    def get_compliance_flags(self, social_job: SocialJob) -> List[Dict]:
        """
        Check for specific compliance issues and return flags.
        """
        flags = []

        # Content compliance checks
        content_issues = self._check_content_compliance(social_job)
        flags.extend(content_issues)

        # Link compliance checks
        link_issues = self._check_link_compliance(social_job)
        flags.extend(link_issues)

        # Media compliance checks
        media_issues = self._check_media_compliance(social_job)
        flags.extend(media_issues)

        # Business compliance checks
        business_issues = self._check_business_compliance(social_job)
        flags.extend(business_issues)

        return flags

    def _check_content_compliance(self, social_job: SocialJob) -> List[Dict]:
        """Check content for compliance issues."""
        flags = []
        content = social_job.content.lower()

        # Prohibited claims detection
        prohibited_patterns = [
            r'\bguaranteed?\b.*\bresults?\b',
            r'\b100%\b.*\beffective\b',
            r'\bno\b.*\brisk\b',
            r'\bmoney\b.*\bback\b.*\bguarantee\b',
        ]

        for pattern in prohibited_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                flags.append({
                    'type': 'prohibited_claim',
                    'severity': 'high',
                    'description': f'Prohibited claim pattern detected: {pattern}',
                    'field': 'content'
                })

        # Contact information in content
        contact_patterns = [
            r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',  # Phone numbers
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Emails
        ]

        for pattern in contact_patterns:
            if re.search(pattern, social_job.content):
                flags.append({
                    'type': 'contact_info',
                    'severity': 'medium',
                    'description': 'Contact information detected in content',
                    'field': 'content'
                })

        return flags

    def _check_link_compliance(self, social_job: SocialJob) -> List[Dict]:
        """Check links for compliance issues."""
        flags = []

        for link in social_job.links:
            url = link.get('url', '')

            # External link checks
            if url.startswith('http'):
                flags.append({
                    'type': 'external_link',
                    'severity': 'low',
                    'description': f'External link: {url}',
                    'field': 'links'
                })

            # URL shortener detection
            try:
                parsed = urlparse(url)
                if parsed.netloc in self.HIGH_RISK_DOMAINS:
                    flags.append({
                        'type': 'url_shortener',
                        'severity': 'high',
                        'description': f'High-risk URL shortener: {parsed.netloc}',
                        'field': 'links'
                    })
            except:
                flags.append({
                    'type': 'malformed_url',
                    'severity': 'medium',
                    'description': f'Malformed URL: {url}',
                    'field': 'links'
                })

        return flags

    def _check_media_compliance(self, social_job: SocialJob) -> List[Dict]:
        """Check media for compliance issues."""
        flags = []

        for media in social_job.media_attachments:
            filename = media.get('filename', '').lower()

            # File extension checks
            suspicious_extensions = ['.exe', '.bat', '.scr', '.pif', '.com']
            if any(filename.endswith(ext) for ext in suspicious_extensions):
                flags.append({
                    'type': 'suspicious_file',
                    'severity': 'critical',
                    'description': f'Suspicious file extension: {filename}',
                    'field': 'media_attachments'
                })

            # File size checks
            file_size = media.get('size', 0)
            max_sizes = {
                'x': 5 * 1024 * 1024,      # 5MB
                'facebook': 10 * 1024 * 1024,  # 10MB
                'instagram': 100 * 1024 * 1024, # 100MB
                'tiktok': 287 * 1024 * 1024,   # 287MB
                'linkedin': 200 * 1024 * 1024, # 200MB
            }

            max_size = max_sizes.get(social_job.channel, 10 * 1024 * 1024)
            if file_size > max_size:
                flags.append({
                    'type': 'file_too_large',
                    'severity': 'medium',
                    'description': f'File size {file_size} exceeds platform limit {max_size}',
                    'field': 'media_attachments'
                })

        return flags

    def _check_business_compliance(self, social_job: SocialJob) -> List[Dict]:
        """Check business rules compliance."""
        flags = []

        # Must have business anchor
        if not social_job.business_anchor_id:
            flags.append({
                'type': 'unanchored_content',
                'severity': 'high',
                'description': 'Content not anchored to business object',
                'field': 'business_anchor'
            })

        # Check anchor type validity
        valid_anchor_types = ['listing', 'project', 'event', 'campaign']
        if social_job.business_anchor_type not in valid_anchor_types:
            flags.append({
                'type': 'invalid_anchor_type',
                'severity': 'medium',
                'description': f'Invalid anchor type: {social_job.business_anchor_type}',
                'field': 'business_anchor_type'
            })

        return flags

    def assess_job(self, social_job: SocialJob) -> Dict:
        """
        Complete risk assessment for a social job.
        Returns comprehensive assessment data.
        """
        risk_score = self.calculate_risk_score(social_job)
        approval_reqs = self.get_approval_requirements(risk_score)
        compliance_flags = self.get_compliance_flags(social_job)

        return {
            'risk_score': risk_score,
            'approval_requirements': approval_reqs,
            'compliance_flags': compliance_flags,
            'overall_risk_level': self._get_risk_level(risk_score),
            'recommendations': self._get_recommendations(risk_score, compliance_flags)
        }

    def _get_risk_level(self, risk_score: int) -> str:
        """Convert risk score to risk level."""
        if risk_score <= 20:
            return 'low'
        elif risk_score <= 50:
            return 'medium'
        elif risk_score <= 80:
            return 'high'
        else:
            return 'critical'

    def _get_recommendations(self, risk_score: int, compliance_flags: List[Dict]) -> List[str]:
        """Generate recommendations based on assessment."""
        recommendations = []

        if risk_score > 50:
            recommendations.append("High risk score - additional review recommended")

        high_severity_flags = [f for f in compliance_flags if f['severity'] == 'high']
        if high_severity_flags:
            recommendations.append(f"Address {len(high_severity_flags)} high-severity compliance flags")

        critical_flags = [f for f in compliance_flags if f['severity'] == 'critical']
        if critical_flags:
            recommendations.append("CRITICAL: Address compliance issues before proceeding")

        if not recommendations:
            recommendations.append("Content appears compliant")

        return recommendations
