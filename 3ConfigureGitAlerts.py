import requests
import sys
import os
import urllib3
import urllib.parse



# --- CONFIGURATION ---
GITLAB_URL = "https://gitlab.com"
# Your Personal Access Token (with 'api' scope)
TOKEN = "private_token"
GRAFANA_WEBHOOK_URL = "https://oncall-prod-us-east-0.grafana.net/oncall/integrations/v1/webhook/****************/"
# Suppress SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# List of projects created with 1ListProjectsFromGroups.py to add Webhook alerts to
PROJECT_PATHS = [
    "group1/project1",
    "group2/project2",
    "group3/project3"
]

# --- SCRIPT ---
headers = {"PRIVATE-TOKEN": TOKEN}
api_base = f"{GITLAB_URL}/api/v4/projects"
total_hooks_created = 0
total_hooks_found = 0

# Loop through each project
for project_path in PROJECT_PATHS:
    try:
        # --- Step 1: Get the Project ID ---
        encoded_path = urllib.parse.quote(project_path, safe='')
        print(f"\nProcessing project: {project_path}...")
        
        project_resp = requests.get(f"{api_base}/{encoded_path}", headers=headers, verify=False, timeout=180)
        
        if project_resp.status_code != 200:
            print(f"❌ ERROR: Project not found or no access: {project_path} (Status {project_resp.status_code})")
            continue
            
        project_id = project_resp.json()['id']
        print(f"--- Found Project ID: {project_id}")

        # --- Step 2: Check for existing webhooks to prevent duplicates ---
        hook_url = f"{api_base}/{project_id}/hooks"
        hook_exists = False
        
        try:
            list_resp = requests.get(hook_url, headers=headers, verify=False, timeout=180)
            list_resp.raise_for_status()
            
            for hook in list_resp.json():
                if hook['url'] == GRAFANA_WEBHOOK_URL:
                    print("--- Grafana webhook already exists. Skipping.")
                    hook_exists = True
                    total_hooks_found += 1
                    break
        except requests.exceptions.RequestException as e:
            print(f"❌ ERROR: Could not list existing webhooks: {e}")
            continue # Skip this project for safety

        # --- Step 3: Create the webhook if it doesn't exist ---
        if not hook_exists:
            payload = {
                "url": GRAFANA_WEBHOOK_URL,
                
                # --- This is the key part ---
                "pipeline_events": True,
                "notify_only_broken_pipelines": True,
                
                # --- Turn off all other noise ---
                "push_events": False,
                "merge_requests_events": False,
                "tag_push_events": False,
                "note_events": False,
                "issue_events": False,
                "job_events": False,
                "deployment_events": False,
                "wiki_page_events": False,
                "releases_events": False,
                "enable_ssl_verification": False # If server is internal
            }
            
            print(f"--- Creating new Grafana webhook for {project_path}...")
            hook_resp = requests.post(hook_url, headers=headers, json=payload, verify=False, timeout=180)

            # A successful update returns 201 Created
            if hook_resp.status_code == 201:
                print(f"✅ Successfully created webhook for: {project_path}")
                total_hooks_created += 1
            else:
                print(f"❌ ERROR: Failed to create webhook for {project_path}:")
                print(f"   Status: {hook_resp.status_code}")
                try:
                    print(f"   Response: {hook_resp.json()}")
                except requests.exceptions.JSONDecodeError:
                    print(f"   Response: {hook_resp.text}")

    except requests.exceptions.RequestException as e:
        print(f"❌ ERROR: A network error occurred for {project_path}: {e}", file=sys.stderr)
    except Exception as e:
        print(f"❌ ERROR: An unknown error occurred for {project_path}: {e}", file=sys.stderr)

print("\n" + "="*40)
print("--- SCRIPT FINISHED ---")
print(f"Total webhooks created: {total_hooks_created}")
print(f"Total webhooks already found: {total_hooks_found}")
input("Press Enter to close this window.")
