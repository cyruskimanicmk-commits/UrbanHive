"""
Custom GraphQL types and scalars.
"""
import graphene
from graphene_django import DjangoObjectType
from datetime import datetime
from properties.models import Project, Parcel


class DateRangeInput(graphene.InputObjectType):
    """Input type for date range filtering."""
    start_date = graphene.DateTime(required=False)
    end_date = graphene.DateTime(required=False)


class LeadFilterInput(graphene.InputObjectType):
    """Input type for filtering leads."""
    name = graphene.String(required=False)
    email = graphene.String(required=False)
    lead_source = graphene.String(required=False)
    status = graphene.String(required=False)
    consent_status = graphene.String(required=False)
    is_deleted = graphene.Boolean(required=False)
    date_range = DateRangeInput(required=False)


class ConsentFilterInput(graphene.InputObjectType):
    """Input type for filtering consents."""
    consent_type = graphene.String(required=False)
    status = graphene.String(required=False)
    user_email = graphene.String(required=False)
    date_range = DateRangeInput(required=False)


class EventFilterInput(graphene.InputObjectType):
    """Input type for filtering events."""
    event_name = graphene.String(required=False)
    event_type = graphene.String(required=False)
    session_id = graphene.String(required=False)
    user_email = graphene.String(required=False)
    path = graphene.String(required=False)
    date_range = DateRangeInput(required=False)


class PaginationInput(graphene.InputObjectType):
    """Input type for pagination."""
    first = graphene.Int(required=False, default_value=20)
    after = graphene.String(required=False)


class ProjectType(DjangoObjectType):
    class Meta:
        model = Project
        fields = (
            "id",
            "name",
            "slug",
            "county",
            "sub_county",
            "ward",
            "latitude",
            "longitude",
            "is_active",
        )


class ParcelType(DjangoObjectType):
    class Meta:
        model = Parcel
        fields = (
            "id",
            "project",
            "parcel_number",
            "title_number",
            "acreage",
            "price_kes",
            "tenure",
            "availability_status",
            "beaconed",
            "has_title_deed",
        )

