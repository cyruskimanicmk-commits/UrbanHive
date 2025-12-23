from rest_framework import status, generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import Role, Scope, UserRoleAssignment, UserScopeAssignment, RevokedToken, SharedSecretRotation
from .serializers import (
    RoleSerializer,
    ScopeSerializer,
    UserRoleAssignmentSerializer,
    UserScopeAssignmentSerializer,
    TokenRevokeSerializer,
    SecretRotationSerializer,
)


class RoleListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    queryset = Role.objects.all().order_by("name")
    serializer_class = RoleSerializer


class ScopeListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    queryset = Scope.objects.all()
    serializer_class = ScopeSerializer


class UserRoleAssignmentView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    queryset = UserRoleAssignment.objects.select_related("staff_user", "role").all()
    serializer_class = UserRoleAssignmentSerializer


class UserScopeAssignmentView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    queryset = UserScopeAssignment.objects.select_related("staff_user", "scope", "role").all()
    serializer_class = UserScopeAssignmentSerializer


class TokenRevokeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = TokenRevokeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class SecretRotationView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    queryset = SharedSecretRotation.objects.select_related("rotated_by").all()
    serializer_class = SecretRotationSerializer
