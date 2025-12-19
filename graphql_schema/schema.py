"""
Main GraphQL schema definition.
"""
import graphene
from graphene_django import DjangoObjectType
from graphene_django.filter import DjangoFilterConnectionField
from django.contrib.auth import get_user_model
from django.db.models import Q
from datetime import datetime
from leads.models import Lead, Company, Campaign
from consent.models import Consent
from analytics.models import Event, DailyKPI
from properties.models import Project, Parcel
from graphene_django.filter import DjangoFilterConnectionField
from .types import ProjectType, ParcelType

User = get_user_model()


# User Type
class UserType(DjangoObjectType):
    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "is_staff")
        interfaces = (graphene.relay.Node,)
        filter_fields = {"email": ["exact", "icontains"]}


# Company Type
class CompanyType(DjangoObjectType):
    class Meta:
        model = Company
        fields = "__all__"
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "name": ["exact", "icontains"],
            "industry": ["exact", "icontains"],
        }


# Campaign Type
class CampaignType(DjangoObjectType):
    class Meta:
        model = Campaign
        fields = "__all__"
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "name": ["exact", "icontains"],
        }


# Lead Type
class LeadType(DjangoObjectType):
    company = graphene.Field(CompanyType)
    campaign = graphene.Field(CampaignType)
    
    class Meta:
        model = Lead
        fields = "__all__"
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "name": ["exact", "icontains"],
            "email": ["exact", "icontains"],
            "phone": ["exact", "icontains"],
            "lead_source": ["exact"],
            "status": ["exact"],
            "consent_status": ["exact"],
            "is_deleted": ["exact"],
            "synced_to_hubspot": ["exact"],
            "synced_to_google_ads": ["exact"],
        }


# Consent Type
class ConsentType(DjangoObjectType):
    user = graphene.Field(UserType)
    
    class Meta:
        model = Consent
        fields = "__all__"
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "consent_type": ["exact"],
            "status": ["exact"],
            "user__email": ["exact", "icontains"],
        }


# Event Type
class EventType(DjangoObjectType):
    user = graphene.Field(UserType)
    
    class Meta:
        model = Event
        fields = "__all__"
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "event_name": ["exact", "icontains"],
            "event_type": ["exact"],
            "session_id": ["exact"],
            "user__email": ["exact", "icontains"],
            "path": ["exact", "icontains"],
            "device_type": ["exact"],
        }


# DailyKPI Type
class DailyKPIType(DjangoObjectType):
    class Meta:
        model = DailyKPI
        fields = "__all__"
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "date": ["exact", "gte", "lte"],
        }


# Query
class Query(graphene.ObjectType):
    # Lead queries
    lead = graphene.relay.Node.Field(LeadType)
    leads = DjangoFilterConnectionField(
        LeadType,
        description="Query leads with filtering and pagination",
    )
    
    def resolve_leads(self, info, **kwargs):
        """Resolve leads query with additional filtering."""
        queryset = Lead.objects.filter(is_deleted=False).select_related("company", "campaign")
        
        # Apply date range filter if provided
        if "createdAt_Gte" in kwargs:
            queryset = queryset.filter(created_at__gte=kwargs["createdAt_Gte"])
        if "createdAt_Lte" in kwargs:
            queryset = queryset.filter(created_at__lte=kwargs["createdAt_Lte"])
        
        return queryset.order_by("-created_at")
    
    # Consent queries
    consent = graphene.relay.Node.Field(ConsentType)
    consents = DjangoFilterConnectionField(
        ConsentType,
        description="Query consents with filtering and pagination",
    )
    
    def resolve_consents(self, info, **kwargs):
        """Resolve consents query with additional filtering."""
        queryset = Consent.objects.all().select_related("user")
        
        # Apply date range filter if provided
        if "timestamp_Gte" in kwargs:
            queryset = queryset.filter(timestamp__gte=kwargs["timestamp_Gte"])
        if "timestamp_Lte" in kwargs:
            queryset = queryset.filter(timestamp__lte=kwargs["timestamp_Lte"])
        
        return queryset.order_by("-timestamp")
    
    # Event queries
    event = graphene.relay.Node.Field(EventType)
    events = DjangoFilterConnectionField(
        EventType,
        description="Query events with filtering and pagination",
    )
    
    def resolve_events(self, info, **kwargs):
        """Resolve events query with additional filtering."""
        queryset = Event.objects.all().select_related("user")
        
        # Apply date range filter if provided
        if "timestamp_Gte" in kwargs:
            queryset = queryset.filter(timestamp__gte=kwargs["timestamp_Gte"])
        if "timestamp_Lte" in kwargs:
            queryset = queryset.filter(timestamp__lte=kwargs["timestamp_Lte"])
        
        return queryset.order_by("-timestamp")
    
    # KPI queries
    daily_kpi = graphene.relay.Node.Field(DailyKPIType)
    daily_kpis = DjangoFilterConnectionField(
        DailyKPIType,
        description="Query daily KPIs with filtering and pagination",
    )
    
    def resolve_daily_kpis(self, info, **kwargs):
        """Resolve daily KPIs query with additional filtering."""
        queryset = DailyKPI.objects.all()
        
        # Apply date range filter if provided
        if "date_Gte" in kwargs:
            queryset = queryset.filter(date__gte=kwargs["date_Gte"])
        if "date_Lte" in kwargs:
            queryset = queryset.filter(date__lte=kwargs["date_Lte"])
        
        return queryset.order_by("-date")
    
    # User query
    user = graphene.relay.Node.Field(UserType)
    users = DjangoFilterConnectionField(UserType)

    # Properties
    project = graphene.relay.Node.Field(ProjectType)
    projects = DjangoFilterConnectionField(ProjectType)
    parcel = graphene.relay.Node.Field(ParcelType)
    parcels = DjangoFilterConnectionField(ParcelType)


schema = graphene.Schema(query=Query)

