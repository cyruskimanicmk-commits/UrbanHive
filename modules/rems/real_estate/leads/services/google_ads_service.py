"""
Google Ads API service for uploading offline conversions.
"""
import logging
import os
from typing import Dict, Any, Optional, Tuple
from datetime import datetime, timezone

# Try to import google-ads, make it optional for migrations
try:
    from google.ads.googleads.client import GoogleAdsClient
    from google.ads.googleads.errors import GoogleAdsException
    from google.ads.googleads.v16.enums.types.conversion_action_type import (
        ConversionActionTypeEnum,
    )
    from google.ads.googleads.v16.resources.types.conversion_upload import (
        ClickConversion,
        ClickConversionResult,
    )
    from google.ads.googleads.v16.services.types.conversion_upload_service import (
        UploadClickConversionsRequest,
    )
    GOOGLE_ADS_AVAILABLE = True
except ImportError:
    GOOGLE_ADS_AVAILABLE = False
    # Create dummy classes for type hints
    GoogleAdsClient = None
    GoogleAdsException = Exception
    ConversionActionTypeEnum = None
    ClickConversion = None
    ClickConversionResult = None
    UploadClickConversionsRequest = None

logger = logging.getLogger(__name__)


class GoogleAdsService:
    """
    Service for interacting with Google Ads API to upload offline conversions.
    """

    def __init__(
        self,
        customer_id: Optional[str] = None,
        conversion_action_id: Optional[str] = None,
        developer_token: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        refresh_token: Optional[str] = None,
    ):
        """
        Initialize Google Ads service.

        Args:
            customer_id: Google Ads customer ID (without dashes, e.g., "1234567890")
            conversion_action_id: Conversion action ID for offline conversions
            developer_token: Google Ads developer token
            client_id: OAuth2 client ID
            client_secret: OAuth2 client secret
            refresh_token: OAuth2 refresh token
        """
        self.customer_id = customer_id or os.getenv("GOOGLE_ADS_CUSTOMER_ID", "")
        self.conversion_action_id = (
            conversion_action_id or os.getenv("GOOGLE_ADS_CONVERSION_ACTION_ID", "")
        )
        self.developer_token = developer_token or os.getenv("GOOGLE_ADS_DEVELOPER_TOKEN", "")
        self.client_id = client_id or os.getenv("GOOGLE_ADS_CLIENT_ID", "")
        self.client_secret = client_secret or os.getenv("GOOGLE_ADS_CLIENT_SECRET", "")
        self.refresh_token = refresh_token or os.getenv("GOOGLE_ADS_REFRESH_TOKEN", "")

        self.client: Optional[GoogleAdsClient] = None
        self._initialize_client()

    def _initialize_client(self):
        """Initialize Google Ads API client."""
        if not GOOGLE_ADS_AVAILABLE:
            logger.warning(
                "Google Ads library not available. Install google-ads package to use this service."
            )
            return
            
        if not all([self.developer_token, self.client_id, self.client_secret, self.refresh_token]):
            logger.warning(
                "Google Ads API credentials not fully configured. "
                "Some features may not work."
            )
            return

        try:
            # Create Google Ads client configuration
            # Note: This requires a google-ads.yaml file or environment variables
            # For production, use service account or OAuth2 credentials
            config = {
                "developer_token": self.developer_token,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "refresh_token": self.refresh_token,
                "use_proto_plus": True,
            }

            self.client = GoogleAdsClient.load_from_dict(config)
            logger.info("Google Ads client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Google Ads client: {str(e)}", exc_info=True)
            self.client = None

    def upload_click_conversion(
        self,
        gclid: str,
        conversion_datetime: datetime,
        conversion_value: Optional[float] = None,
        currency_code: str = "USD",
        order_id: Optional[str] = None,
        external_attribution_data: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Upload a click conversion to Google Ads.

        Args:
            gclid: Google Click ID (GCLID)
            conversion_datetime: When the conversion occurred
            conversion_value: Value of the conversion (optional)
            currency_code: Currency code (default: USD)
            order_id: Order ID for the conversion (optional)
            external_attribution_data: Additional attribution data (optional)

        Returns:
            Tuple of (success: bool, conversion_action_id: Optional[str], error_message: Optional[str])
        """
        if not self.client:
            error_msg = "Google Ads client not initialized. Check credentials."
            logger.error(error_msg)
            return False, None, error_msg

        if not self.customer_id:
            error_msg = "Google Ads customer ID not configured."
            logger.error(error_msg)
            return False, None, error_msg

        if not self.conversion_action_id:
            error_msg = "Google Ads conversion action ID not configured."
            logger.error(error_msg)
            return False, None, error_msg

        if not gclid:
            error_msg = "GCLID is required for conversion upload."
            logger.error(error_msg)
            return False, None, error_msg

        try:
            # Create click conversion
            click_conversion = ClickConversion()
            click_conversion.gclid = gclid
            click_conversion.conversion_action = (
                f"customers/{self.customer_id}/conversionActions/{self.conversion_action_id}"
            )
            
            # Set conversion datetime
            # Google Ads expects the datetime in the account's timezone
            # Convert to proper format (YYYY-MM-DD HH:MM:SS+TZ:TZ)
            if conversion_datetime.tzinfo is None:
                # If naive datetime, assume UTC
                conversion_datetime = conversion_datetime.replace(tzinfo=timezone.utc)
            
            # Format for Google Ads API (UTC timezone)
            # Convert to UTC and format as: YYYY-MM-DD HH:MM:SS+TZ:TZ
            utc_datetime = conversion_datetime.astimezone(timezone.utc)
            click_conversion.conversion_date_time = utc_datetime.strftime("%Y-%m-%d %H:%M:%S+00:00")

            # Set conversion value if provided
            if conversion_value is not None:
                click_conversion.conversion_value = float(conversion_value)
                click_conversion.currency_code = currency_code

            # Set order ID if provided
            if order_id:
                click_conversion.order_id = str(order_id)

            # Set external attribution data if provided
            if external_attribution_data:
                # Add custom variables or external attribution data
                # This depends on your conversion action configuration
                pass

            # Create upload request
            request = UploadClickConversionsRequest()
            request.customer_id = self.customer_id
            request.conversions = [click_conversion]
            request.partial_failure = True  # Continue processing other conversions if one fails

            # Upload conversion
            conversion_upload_service = self.client.get_service("ConversionUploadService")
            response = conversion_upload_service.upload_click_conversions(request=request)

            # Check for partial failures
            if response.partial_failure_error:
                error_msg = f"Partial failure: {response.partial_failure_error.message}"
                logger.warning(error_msg)
                return False, None, error_msg

            # Check results
            if response.results:
                result: ClickConversionResult = response.results[0]
                if result.gclid:
                    logger.info(
                        f"Successfully uploaded conversion for GCLID: {gclid}, "
                        f"Conversion Action: {result.conversion_action}"
                    )
                    return True, result.conversion_action, None
                else:
                    error_msg = "Conversion upload returned no results"
                    logger.error(error_msg)
                    return False, None, error_msg
            else:
                error_msg = "No results returned from conversion upload"
                logger.error(error_msg)
                return False, None, error_msg

        except GoogleAdsException as e:
            error_msg = f"Google Ads API error: {str(e)}"
            logger.error(error_msg, exc_info=True)
            
            # Extract error details
            for error in e.failure.errors:
                logger.error(f"Error: {error.error_code.error_code}")
                logger.error(f"Message: {error.message}")
            
            return False, None, error_msg

        except Exception as e:
            error_msg = f"Unexpected error uploading conversion: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return False, None, error_msg

    def upload_click_conversions_batch(
        self,
        conversions: list[Dict[str, Any]],
    ) -> Tuple[int, int, list[Dict[str, Any]]]:
        """
        Upload multiple click conversions in a batch.

        Args:
            conversions: List of conversion dictionaries, each containing:
                - gclid: Google Click ID
                - conversion_datetime: When conversion occurred
                - conversion_value: Optional conversion value
                - currency_code: Currency code (default: USD)
                - order_id: Optional order ID

        Returns:
            Tuple of (successful_count: int, failed_count: int, errors: list)
        """
        if not self.client:
            logger.error("Google Ads client not initialized")
            return 0, len(conversions), [
                {"error": "Google Ads client not initialized"} for _ in conversions
            ]

        successful = 0
        failed = 0
        errors = []

        for conversion in conversions:
            success, _, error_msg = self.upload_click_conversion(
                gclid=conversion.get("gclid"),
                conversion_datetime=conversion.get("conversion_datetime"),
                conversion_value=conversion.get("conversion_value"),
                currency_code=conversion.get("currency_code", "USD"),
                order_id=conversion.get("order_id"),
            )

            if success:
                successful += 1
            else:
                failed += 1
                errors.append({"gclid": conversion.get("gclid"), "error": error_msg})

        logger.info(
            f"Batch conversion upload completed: {successful} successful, {failed} failed"
        )

        return successful, failed, errors

