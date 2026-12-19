import type { BadgeTone } from "../../components/ui/Badge";

export function auditEventTone(eventType: string): BadgeTone {
  switch (eventType) {
    case "login_success":
    case "password_changed":
    case "role_assigned":
      return "success";
    case "login_failed":
    case "password_change_failed":
      return "danger";
    default:
      return "neutral";
  }
}
