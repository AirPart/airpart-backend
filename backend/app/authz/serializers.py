from rest_framework import serializers


class RoleAssignmentSerializer(serializers.Serializer):
    role_name = serializers.CharField(max_length=150, required=True)

    def validate_role_name(self, value):
        from app.authz.models import Role
        if not Role.objects.filter(name=value).exists():
            raise serializers.ValidationError(f"Role with name '{value}' does not exist.")
        return value
