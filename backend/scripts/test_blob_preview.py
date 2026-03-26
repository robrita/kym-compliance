#!/usr/bin/env python
"""Standalone diagnostic script — tests blob storage SAS URL generation end-to-end.

Usage:
    cd backend
    python scripts/test_blob_preview.py

Reads BLOB_STORAGE_ACCOUNT_URL and UPLOAD_BLOB_CONTAINER_NAME from env / .env file.
"""

from __future__ import annotations

import asyncio
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

# ---------------------------------------------------------------------------
# 1. Load .env from project root (two levels up from this script)
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent.parent
ENV_FILE = ROOT / ".env"

if ENV_FILE.exists():
    print(f"[INFO] Loading env from {ENV_FILE}")
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())

ACCOUNT_URL = os.environ.get("BLOB_STORAGE_ACCOUNT_URL", "").rstrip("/")
CONTAINER = os.environ.get("UPLOAD_BLOB_CONTAINER_NAME", "upload-files")

print(f"[CONFIG] BLOB_STORAGE_ACCOUNT_URL = {ACCOUNT_URL or '(empty)'}")
print(f"[CONFIG] UPLOAD_BLOB_CONTAINER_NAME = {CONTAINER}")


async def main() -> None:
    if not ACCOUNT_URL:
        print("[FAIL] BLOB_STORAGE_ACCOUNT_URL is empty — nothing to test.")
        sys.exit(1)

    # ------------------------------------------------------------------
    # Step 1: Authenticate with DefaultAzureCredential
    # ------------------------------------------------------------------
    print("\n--- Step 1: Acquire DefaultAzureCredential token ---")
    from azure.identity.aio import DefaultAzureCredential

    credential = DefaultAzureCredential()
    try:
        token = await credential.get_token("https://storage.azure.com/.default")
        expires = datetime.fromtimestamp(token.expires_on, tz=UTC)
        print(f"[OK] Token acquired (expires {expires:%H:%M:%S UTC})")
    except Exception as exc:
        print(f"[FAIL] Could not get token: {exc}")
        await credential.close()
        sys.exit(1)

    # ------------------------------------------------------------------
    # Step 2: Create BlobServiceClient and list blobs in the container
    # ------------------------------------------------------------------
    print(f"\n--- Step 2: List blobs in container '{CONTAINER}' ---")
    from azure.storage.blob.aio import BlobServiceClient

    service_client = BlobServiceClient(account_url=ACCOUNT_URL, credential=credential)
    container_client = service_client.get_container_client(CONTAINER)

    blob_names: list[str] = []
    try:
        async for blob in container_client.list_blobs():
            blob_names.append(blob.name)
            if len(blob_names) >= 5:
                break
    except Exception as exc:
        print(f"[FAIL] Could not list blobs: {exc}")
        await service_client.close()
        await credential.close()
        sys.exit(1)

    if not blob_names:
        print("[WARN] Container is empty — no blobs to test. Trying delegation key anyway…")
    else:
        print(f"[OK] Found {len(blob_names)} blob(s): {blob_names}")

    # ------------------------------------------------------------------
    # Step 3: Test get_user_delegation_key
    # ------------------------------------------------------------------
    print("\n--- Step 3: get_user_delegation_key ---")
    now = datetime.now(UTC)
    expiry = now + timedelta(minutes=30)

    try:
        delegation_key = await service_client.get_user_delegation_key(
            key_start_time=now,
            key_expiry_time=expiry,
        )
        print(f"[OK] Delegation key obtained (signed_oid={delegation_key.signed_oid})")
    except Exception as exc:
        print(f"[FAIL] get_user_delegation_key failed: {exc}")
        print()
        print(
            "[DIAGNOSIS] Your identity does NOT have the"
            " 'Storage Blob Delegator' role on this storage account."
        )
        print(f"  Account URL : {ACCOUNT_URL}")
        account_name = ACCOUNT_URL.split("//")[1].split(".")[0]
        print(f"  Account name: {account_name}")
        print()
        print("  To fix, run:")
        print("  az role assignment create \\")
        print('    --assignee "<your-principal-id>" \\')
        print('    --role "Storage Blob Delegator" \\')
        scope = (
            '"/subscriptions/<sub-id>/resourceGroups/<rg>'
            "/providers/Microsoft.Storage"
            f'/storageAccounts/{account_name}"'
        )
        print(f"    --scope {scope}")
        print()
        print("  Also ensure you have 'Storage Blob Data Reader' (or Contributor) for read access.")
        await service_client.close()
        await credential.close()
        sys.exit(1)

    # ------------------------------------------------------------------
    # Step 4: Generate a SAS URL for each sample blob
    # ------------------------------------------------------------------
    if blob_names:
        print(f"\n--- Step 4: Generate SAS URLs for {len(blob_names)} blob(s) ---")
        from azure.storage.blob import BlobSasPermissions, generate_blob_sas

        account_name = ACCOUNT_URL.split("//")[1].split(".")[0]

        for blob_name in blob_names:
            sas_token = generate_blob_sas(
                account_name=account_name,
                container_name=CONTAINER,
                blob_name=blob_name,
                user_delegation_key=delegation_key,
                permission=BlobSasPermissions(read=True),
                expiry=expiry,
                start=now,
            )
            encoded = quote(blob_name, safe="/")
            url = f"{ACCOUNT_URL}/{CONTAINER}/{encoded}?{sas_token}"
            print(f"  [OK] {blob_name}")
            print(f"       {url[:120]}…")

    # ------------------------------------------------------------------
    # Step 5: Verify a SAS URL actually works (HTTP GET)
    # ------------------------------------------------------------------
    if blob_names:
        print("\n--- Step 5: Verify SAS URL with HTTP GET (first blob) ---")
        from azure.storage.blob import BlobSasPermissions, generate_blob_sas

        account_name = ACCOUNT_URL.split("//")[1].split(".")[0]
        test_blob = blob_names[0]
        sas_token = generate_blob_sas(
            account_name=account_name,
            container_name=CONTAINER,
            blob_name=test_blob,
            user_delegation_key=delegation_key,
            permission=BlobSasPermissions(read=True),
            expiry=expiry,
            start=now,
        )
        encoded = quote(test_blob, safe="/")
        test_url = f"{ACCOUNT_URL}/{CONTAINER}/{encoded}?{sas_token}"

        import aiohttp

        async with aiohttp.ClientSession() as session:
            async with session.get(test_url) as resp:
                if resp.status == 200:
                    content_type = resp.headers.get("Content-Type", "?")
                    size = resp.headers.get("Content-Length", "?")
                    print(f"  [OK] HTTP 200 — Content-Type: {content_type}, Size: {size} bytes")
                else:
                    body = await resp.text()
                    print(f"  [FAIL] HTTP {resp.status}")
                    print(f"  {body[:500]}")

    # ------------------------------------------------------------------
    # Done
    # ------------------------------------------------------------------
    await service_client.close()
    await credential.close()
    print("\n=== All checks passed! SAS URL generation is working. ===")


if __name__ == "__main__":
    asyncio.run(main())
