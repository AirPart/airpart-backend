import type {
  AuthzRoleName,
  RoleAssignmentResponseDto,
} from "@airpart/api-types";
import { api } from "../../lib/api-client";

export function assignUserRole(
  userId: number,
  roleName: AuthzRoleName,
): Promise<RoleAssignmentResponseDto> {
  return api.post<RoleAssignmentResponseDto>(`/authz/users/${userId}/roles/`, {
    role_name: roleName,
  });
}
