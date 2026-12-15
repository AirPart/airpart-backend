"""
Tests for drift detection between backend PermissionCode constants and
frontend TypeScript contract in packages/api-types/src/index.ts.
Conforms to ADR 0011.
"""

from pathlib import Path
import re

from app.authz.constants import PermissionCode


def test_permission_code_contract_in_sync_with_frontend():
    """
    Ensure PermissionCode in backend matches PERMISSION_CODES in packages/api-types.
    Fails the build if a permission is added/removed in one side but forgotten in the other.
    """
    # Navigate from backend/app/tests to repo root
    repo_root = Path(__file__).resolve().parent.parent.parent.parent
    ts_file = repo_root / "packages" / "api-types" / "src" / "index.ts"

    assert ts_file.exists(), f"Frontend contract file not found at: {ts_file}"

    ts_content = ts_file.read_text(encoding="utf-8")

    # Match items inside PERMISSION_CODES = [ ... ] as const
    pattern = r'PERMISSION_CODES\s*=\s*\[(.*?)\]\s*as\s*const'
    match = re.search(pattern, ts_content, re.DOTALL)
    assert match, "Could not locate PERMISSION_CODES array in packages/api-types/src/index.ts"

    raw_items = match.group(1)
    frontend_codes = set(re.findall(r'["\']([a-zA-Z0-9_:]+)["\']', raw_items))
    backend_codes = set(PermissionCode.values())

    diff_backend_missing = frontend_codes - backend_codes
    diff_frontend_missing = backend_codes - frontend_codes

    error_msg = []
    if diff_backend_missing:
        error_msg.append(
            f"Permissions present in frontend but missing in backend PermissionCode: {diff_backend_missing}"
        )
    if diff_frontend_missing:
        error_msg.append(
            f"Permissions present in backend but missing in frontend PERMISSION_CODES: {diff_frontend_missing}"
        )

    assert not error_msg, "\n".join(error_msg)
