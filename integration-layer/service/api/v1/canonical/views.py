"""Canonical registry API views."""
from django.core.exceptions import ValidationError
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.services import CanonicalRegistryService
from .serializers import (
    CanonicalEntitySerializer,
    DealContextValidationSerializer,
)


class CanonicalEntityView(APIView):
    """Register or fetch canonical entities."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        entity_type = request.query_params.get("entity_type")
        entity_id = request.query_params.get("entity_id")
        if not entity_type or not entity_id:
            return Response(
                {"detail": "entity_type and entity_id query params are required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            entity = CanonicalRegistryService.get_entity(entity_type, entity_id)
        except ValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)

        return Response(
            {
                "id": str(entity.id),
                "entity_type": entity.entity_type,
                "entity_id": str(entity.entity_id),
                "source_system": entity.source_system,
                "metadata": entity.metadata,
                "created_at": entity.created_at,
                "updated_at": entity.updated_at,
            }
        )

    def post(self, request):
        serializer = CanonicalEntitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        entity = CanonicalRegistryService.register_entity(
            entity_type=serializer.validated_data["entity_type"],
            entity_id=serializer.validated_data["entity_id"],
            source_system=serializer.validated_data["source_system"],
            metadata=serializer.validated_data.get("metadata"),
        )

        return Response(
            {
                "id": str(entity.id),
                "entity_type": entity.entity_type,
                "entity_id": str(entity.entity_id),
                "source_system": entity.source_system,
                "metadata": entity.metadata,
                "created_at": entity.created_at,
                "updated_at": entity.updated_at,
            },
            status=status.HTTP_201_CREATED,
        )


class DealContextValidationView(APIView):
    """Validate that deal/listing/plot identifiers align in canonical registry."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = DealContextValidationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        is_valid, reason = CanonicalRegistryService.validate_deal_context(
            deal_id=serializer.validated_data["deal_id"],
            listing_id=serializer.validated_data["listing_id"],
            plot_id=serializer.validated_data["plot_id"],
        )

        status_code = status.HTTP_200_OK if is_valid else status.HTTP_409_CONFLICT
        return Response({"valid": is_valid, "detail": reason}, status=status_code)
