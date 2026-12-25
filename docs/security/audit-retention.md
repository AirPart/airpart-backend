# Authentication Audit Log Retention Policy

- **Status:** Active
- **Data owner:** Security Lead
- **Technical custodian:** Backend Lead
- **Scope:** `auth_audit_logs` table (`app.accounts.AuthAuditLog`)
- **Related:** [ADR 0006](../../knowledge-base/adr/0006-auth-audit-log-and-retention.md),
  [Auth audit events](../../knowledge-base/auth-audit-events.md)

## Retention Policy

- Authentication audit records are retained for **at least 90 days** from the
  event timestamp.
- The default retention window is **90 days**, configured through the
  `AUDIT_LOG_RETENTION_DAYS` environment variable (default `90` in
  `backend/config/settings.py`).
- Production deployments must not configure the retention window below 90 days.
  Any exception requires written approval from the Security Lead and must be
  limited in time.
- Records become eligible for purging once their `timestamp` is older than the
  configured retention window.

## Data Owner

The **Security Lead** is the data owner and is responsible for:

- Approving retention and purge settings.
- Reviewing audit log access and retention compliance.
- Approving legal/incident holds and any premature purge exceptions.

The **Backend Lead** is the technical custodian and maintains the endpoint,
redaction service, purge command, and scheduled execution.

## Access Management

- **REST API:** `GET /api/auth/audit-logs` is a read-only DRF endpoint.
- **Authorization:** Requests require a valid JWT access token. Access is
  granted only to:
  - staff users (`is_staff`), or
  - users holding the canonical `audit:view` RBAC permission.
- Regular authenticated users receive `403 Forbidden`; anonymous requests
  receive `401 Unauthorized`.
- **Read-only guarantee:** The endpoint exposes only `GET`/`HEAD`/`OPTIONS`.
  `POST`, `PUT`, `PATCH`, and `DELETE` return `405 Method Not Allowed`.
  Django Admin registration for `AuthAuditLog` is also read-only
  (`has_add_permission`, `has_change_permission`, and `has_delete_permission`
  return `False`).
- **Pagination:** Results are always paginated (`page`, optional `page_size`
  up to 100; default page size 20), returning `count`, `next`, `previous`, and
  `results`.
- **Filters:** Supported query parameters:
  - `event_type`: one of `login_success`, `login_failed`,
    `password_changed`, `role_assigned`.
  - `user`: user primary key or username.
  - `date_from` / `date_to`: ISO date or datetime range
    (aliases: `start_date`/`end_date`, `from`/`to`).
- **Sensitive data:** Passwords, password hashes, and tokens are never stored
  in audit metadata; redaction is centralised in the audit write service.

## Archiving Procedure

Before purging, the Security Lead may request an archive of records outside the
hot retention window:

1. Export the eligible rows (those older than the retention cutoff) from
   `auth_audit_logs` using an approved read-only database export or Django ORM
   script.
2. Store the export in the approved encrypted archive location with access
   restricted to the Security Lead and Backend Lead.
3. Record the archive date, row count, cutoff timestamp, checksum, and storage
   location in the change/security ticket.
4. Verify the archive is readable and complete before purging source rows.

Archiving is optional for normal 90-day operation and mandatory when the
organization needs a longer investigation or compliance retention period.

## Purge Procedure

Purge is executed by the Django management command:

```bash
python manage.py purge_auth_audit_logs --days 90
```

- `--days N` overrides the configured retention window for that run.
- `--dry-run` reports how many rows would be deleted without modifying data.

### Scheduled Execution

Run the purge daily during low-traffic hours, for example via cron:

```cron
0 2 * * * cd /app && python manage.py purge_auth_audit_logs >> /var/log/airpart-audit-purge.log 2>&1
```

### Standard Operating Procedure

1. Confirm no active incident or legal hold requires keeping records beyond
   the normal window.
2. Run the command with `--dry-run` and review the reported row count.
3. Verify the cutoff matches the approved retention setting (at least 90 days).
4. Run the purge command and record the result in the operations log.
5. Alert the Security Lead on unexpected spikes, failures, or purge results.

### Legal / Incident Hold

If an investigation or legal hold is active, pause the scheduled purge and
extend the retention window until the Security Lead clears the hold. Archived
copies are handled according to the hold requirements.

## Review

This policy is reviewed at least annually, and whenever the audit schema,
access model, or applicable regulatory requirements change.
