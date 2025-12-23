from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# Create a router and register our viewsets with it.
router = DefaultRouter()
router.register(r'categories', views.CategoryViewSet)
router.register(r'subcategories', views.SubCategoryViewSet, basename='subcategory')
router.register(r'locations', views.LocationViewSet, basename='location')
router.register(r'inventory', views.InventoryItemViewSet, basename='inventoryitem')
router.register(r'payment-plans', views.PaymentPlanViewSet)

# Listings have nested routes for related resources
listings_router = DefaultRouter()
listings_router.register(r'listings', views.ListingViewSet, basename='listing')

# The API URLs are now determined automatically by the router.
urlpatterns = [
    path('', include(router.urls)),
    
    # Nested routes for listings
    path('listings/<int:listing_pk>/media/', 
         views.ListingMediaViewSet.as_view({
             'get': 'list',
             'post': 'create'
         }), name='listing-media-list'),
    path('listings/<int:listing_pk>/media/<int:pk>/', 
         views.ListingMediaViewSet.as_view({
             'get': 'retrieve',
             'put': 'update',
             'patch': 'partial_update',
             'delete': 'destroy'
         }), name='listing-media-detail'),
    
    path('listings/<int:listing_pk>/payment-options/', 
         views.ListingPaymentPlanViewSet.as_view({
             'get': 'list',
             'post': 'create'
         }), name='listing-payment-options-list'),
    path('listings/<int:listing_pk>/payment-options/<int:pk>/', 
         views.ListingPaymentPlanViewSet.as_view({
             'get': 'retrieve',
             'put': 'update',
             'patch': 'partial_update',
             'delete': 'destroy'
         }), name='listing-payment-options-detail'),
    
    path('listings/<int:listing_pk>/demand/', 
         views.DemandScoreViewSet.as_view({
             'get': 'retrieve',
         }), name='listing-demand'),
    
    # Custom actions
    path('listings/<int:pk>/publish/', 
         views.ListingViewSet.as_view({'post': 'publish'}), 
         name='listing-publish'),
    
    # Include the standard listing routes
    path('', include(listings_router.urls)),
    
    # Search endpoint
    path('search/listings/', 
         views.ListingViewSet.as_view({'post': 'search'}), 
         name='listing-search'),
    
    # Leaderboard endpoint
    path('demand/leaderboard/', 
         views.DemandScoreViewSet.as_view({'get': 'leaderboard'}), 
         name='demand-leaderboard'),
]
