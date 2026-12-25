from app.authz.permissions import HasPermissionCode
from app.authz.serializers import RoleAssignmentSerializer
from app.authz.services.role_service import RoleAssignmentService
from django.core.exceptions import ValidationError
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class AssignRoleAPIView(APIView):
    """
    API endpoint to assign a role to a user.

    Requires 'roles:assign' permission.

    Method: POST /api/authz/users/{id}/roles/

    Body:
        {
            "role_name": "WAREHOUSE_MANAGER"
        }

    Response:
        {
            "message": "Role assigned successfully.",
            "user_id": "uuid",
            "role_name": "WAREHOUSE_MANAGER"
        }
    """

    permission_classes = [IsAuthenticated, HasPermissionCode]
    required_permission = "roles:assign"

    def post(self, request, user_id, format=None):
        """
        Assign a role to a user.

        Only users with 'roles:assign' permission can perform this action.

        Args:
            request: HTTP request
            user_id: Primary key of the target user
            format: Optional format suffix

        Returns:
            201 Created with role assignment details
            400 Bad Request if validation fails
            403 Forbidden if user lacks 'roles:assign' permission
        """
        serializer = RoleAssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        role_name = serializer.validated_data["role_name"]

        try:
            user_role = RoleAssignmentService.assign_role_to_user(
                target_user_id=str(user_id),
                role_name=role_name,
                assigned_by=request.user,
                request=request,
            )
        except ValidationError as e:
            return Response({"detail": e.messages}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "message": "Role assigned successfully.",
                "user_id": str(user_role.user.id),
                "role_name": user_role.role.name,
            },
            status=status.HTTP_201_CREATED,
        )
