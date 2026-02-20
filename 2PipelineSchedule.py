import requests
import sys
import urllib3
import urllib.parse

# --- CONFIGURATION ---
GITLAB_URL = "https://gitlab.com"  
# Your Personal Access Token (with 'api' scope)
PRIVATE_TOKEN = "private_token" 
# Suppress SSL warning
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# List of projects created with 1ListProjectsFromGroups.py to add the schedule to (e.g., 'group/project-name'). Shouldn't be an issue if a project doesn't have a CI/CD set up.
PROJECT_PATHS = [
    "group1/project1",
    "group2/project2",
    "group3/project3"
]

# --- SCHEDULE DETAILS ---
SCHEDULE_DESCRIPTION = "Monthly Main Branch Run"
# This cron means "At 02:00 on the 1st Sunday of every month"
CRON_EXPRESSION = "0 2 * * 0#1" 

# --- SCRIPT ---
headers = {"PRIVATE-TOKEN": PRIVATE_TOKEN}
api_base = f"{GITLAB_URL}/api/v4/projects"
total_schedules_created = 0
total_schedules_deleted = 0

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
            
        # --- Step 2: Fetch the default branch for each project ---
        project_data = project_resp.json()
        project_id = project_data['id']
        default_branch = project_data.get('default_branch')

        if not default_branch:
            print(f"❌ ERROR: Project {project_path} has no default branch set (is it empty?). Skipping.")
            continue

        # Build the unambiguous branch ref, e.g., "refs/heads/master" or "refs/heads/main"
        branch_ref = f"refs/heads/{default_branch}"
        print(f"--- Found Project ID: {project_id} (Default Branch: {default_branch})")

        # --- Step 3: List all existing schedules for the project ---
        list_url = f"{api_base}/{project_id}/pipeline_schedules"
        list_resp = requests.get(list_url, headers=headers, verify=False, timeout=180)
        
        if list_resp.status_code != 200:
            print(f"❌ ERROR: Could not list schedules for {project_path}. Skipping.")
            continue
        
        # --- Step 4: Find and delete any duplicates ---
        print("--- Checking for existing schedules...")
        for schedule in list_resp.json():
            if schedule['description'] == SCHEDULE_DESCRIPTION:
                print(f"--- Found duplicate: '{schedule['description']}' (ID: {schedule['id']}). Deleting it.")
                delete_id = schedule['id']
                delete_url = f"{api_base}/{project_id}/pipeline_schedules/{delete_id}"
                
                delete_resp = requests.delete(delete_url, headers=headers, verify=False, timeout=180)
                
                # A successful deletion returns 204 No Content
                if delete_resp.status_code == 204:
                    print("--- Successfully deleted duplicate.")
                    total_schedules_deleted += 1
                else:
                    print(f"❌ ERROR: Failed to delete duplicate schedule {delete_id}. Status: {delete_resp.status_code}")

        # --- Step 5: Create the new schedule ---
        schedule_url = f"{api_base}/{project_id}/pipeline_schedules"
        payload = {
            'description': SCHEDULE_DESCRIPTION,
            'cron': CRON_EXPRESSION,
            'ref': branch_ref,
            'cron_timezone': 'Etc/UTC',
            'active': True
        }
        
        print(f"--- Creating new schedule for {project_path}...")
        schedule_resp = requests.post(schedule_url, headers=headers, json=payload, verify=False, timeout=180)

        # A successful creation returns status 201
        if schedule_resp.status_code == 201:
            print(f"✅ Successfully created schedule for: {project_path}")
            total_schedules_created += 1
        else:
            print(f"❌ ERROR: Failed to create new schedule for {project_path}:")
            print(f"   Status: {schedule_resp.status_code}")
            print(f"   Response: {schedule_resp.json()}")

    except requests.exceptions.RequestException as e:
        print(f"❌ ERROR: A network error occurred for {project_path}: {e}", file=sys.stderr)
    except Exception as e:
        print(f"❌ ERROR: An unknown error occurred for {project_path}: {e}", file=sys.stderr)

print("\n" + "="*40)
print("--- SCRIPT FINISHED ---")
print(f"Total schedules created: {total_schedules_created}")
print(f"Total old schedules deleted: {total_schedules_deleted}")
input("Press Enter to close this window.")
