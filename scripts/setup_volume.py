#!/usr/bin/env python3
"""
One-time Railway Volume setup script.

Creates a persistent volume for the HuggingFace model cache and app data,
then sets the required environment variables.

Usage:
  export RAILWAY_API_TOKEN=<your_token>      # railway.com → Account Settings → Tokens
  export RAILWAY_PROJECT_ID=<project_id>     # from URL: railway.com/project/<ID>
  export RAILWAY_SERVICE_ID=<service_id>     # Railway → myAgent service → Settings
  python scripts/setup_volume.py
"""

import json
import os
import sys
import urllib.request

API_URL = "https://backboard.railway.com/graphql/v2"

ENV_VARS_TO_SET = {
    "HF_HOME": "/data/hf_cache",
    "DATA_DIR": "/data/app",
}


def gql(token: str, query: str, variables: dict):
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode()}") from e
    if "errors" in data:
        raise RuntimeError(json.dumps(data["errors"], ensure_ascii=False, indent=2))
    return data["data"]


def get_environment_id(token: str, project_id: str) -> str:
    """Return the ID of the 'production' environment (or the first one)."""
    data = gql(token, """
        query Project($id: String!) {
          project(id: $id) {
            environments { edges { node { id name } } }
          }
        }
    """, {"id": project_id})
    envs = [e["node"] for e in data["project"]["environments"]["edges"]]
    if not envs:
        raise RuntimeError("No environments found in this project.")
    # Prefer 'production', otherwise take the first
    for env in envs:
        if env["name"].lower() == "production":
            return env["id"]
    print(f"  ⚠ No 'production' environment found — using '{envs[0]['name']}'")
    return envs[0]["id"]


def create_volume(token: str, project_id: str, service_id: str, mount_path: str) -> str:
    """Create volume and attach it to the service. Returns the new volume ID."""
    data = gql(token, """
        mutation VolumeCreate($input: VolumeCreateInput!) {
          volumeCreate(input: $input) { id }
        }
    """, {"input": {
        "projectId": project_id,
        "serviceId": service_id,
        "mountPath": mount_path,
    }})
    return data["volumeCreate"]["id"]


def upsert_variable(token: str, project_id: str, service_id: str, env_id: str, name: str, value: str):
    """Set a single environment variable (no auto-redeploy triggered)."""
    gql(token, """
        mutation VariableUpsert($input: VariableUpsertInput!) {
          variableUpsert(input: $input)
        }
    """, {"input": {
        "projectId": project_id,
        "serviceId": service_id,
        "environmentId": env_id,
        "name": name,
        "value": value,
    }})


def main():
    token = os.environ.get("RAILWAY_API_TOKEN", "").strip()
    project_id = os.environ.get("RAILWAY_PROJECT_ID", "").strip()
    service_id = os.environ.get("RAILWAY_SERVICE_ID", "").strip()

    missing = [k for k, v in [
        ("RAILWAY_API_TOKEN", token),
        ("RAILWAY_PROJECT_ID", project_id),
        ("RAILWAY_SERVICE_ID", service_id),
    ] if not v]

    if missing:
        print("❌ Missing environment variables:")
        for m in missing:
            print(f"   export {m}=<value>")
        print()
        print("  RAILWAY_API_TOKEN  →  railway.com → Account Settings → Tokens → New Token")
        print("  RAILWAY_PROJECT_ID →  railway.com/project/<PROJECT_ID>  (from URL)")
        print("  RAILWAY_SERVICE_ID →  Railway → myAgent service → Settings → Service ID")
        sys.exit(1)

    print("🚂 Railway Volume Setup")
    print(f"   Project: {project_id}")
    print(f"   Service: {service_id}")
    print()

    # Step 1: Resolve environment ID
    print("1/3  Resolving environment ID...")
    env_id = get_environment_id(token, project_id)
    print(f"     ✓ Environment: {env_id}")

    # Step 2: Create volume
    print("2/3  Creating volume (mount path: /data)...")
    volume_id = create_volume(token, project_id, service_id, "/data")
    print(f"     ✓ Volume created: {volume_id}")

    # Step 3: Set env vars
    print("3/3  Setting environment variables...")
    # Set both env vars in a single API call
    gql(token, """
        mutation VariableCollectionUpsert($input: VariableCollectionUpsertInput!) {
          variableCollectionUpsert(input: $input)
        }
    """, {"input": {
        "projectId": project_id,
        "serviceId": service_id,
        "environmentId": env_id,
        "variables": ENV_VARS_TO_SET,
    }})
    for name, value in ENV_VARS_TO_SET.items():
        print(f"     ✓ {name}={value}")

    print()
    print("✅ Done! Next step: redeploy myAgent in Railway for changes to take effect.")
    print("   The HuggingFace model will download automatically on first boot (~400MB).")
    print("   All subsequent deploys will reuse the cached model from /data/hf_cache.")


if __name__ == "__main__":
    main()
