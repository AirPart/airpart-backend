from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError
from app.authz.serializers import RoleAssignmentSerializer
from app.authz.services.role_service import RoleAssignmentService


class AssignRoleAPIView(APIView):
    """
    API endpoint to assign a role to a user.
    Method: POST /api/authz/users/{id}/roles/
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, user_id, format=None):
        serializer = RoleAssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        role_name = serializer.validated_data["role_name"]

        try:
            user_role = RoleAssignmentService.assign_role_to_user(
                target_user_id=str(user_id),
                role_name=role_name,
                assigned_by=request.user
            )
        except ValidationError as e:
            return Response({"detail": e.messages}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "message": "Role assigned successfully.",
                "user_id": str(user_role.user.id),
                "role_name": user_role.role.name,
            },
            status=status.HTTP_201_CREATED
        )
