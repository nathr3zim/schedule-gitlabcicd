import requests
import sys
import os
import urllib3
import urllib.parse

# --- CONFIGURATION ---
GITLAB_URL = "https://gitlab.com"
# Your Personal Access Token (with 'api' scope)
TOKEN = "private_token"
# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# List of groups
GROUP_NAMES = [
    "gitlabgroup1",
    "gitlabgroup2",
    "gitlabgroup3"
]

# --- SCRIPT ---
headers = {"PRIVATE-TOKEN": TOKEN}
all_project_paths = []

print(f"Connecting to {GITLAB_URL}...")

# Loop through each group name in the list
for group_name in GROUP_NAMES:
    
    # URL-encode the group name
    encoded_group_name = urllib.parse.quote(group_name, safe='')
    api_url = f"{GITLAB_URL}/api/v4/groups/{encoded_group_name}/projects"

    print(f"\n--- Processing Group: '{group_name}' ---")

    params = {
        "include_subgroups": "true",
        "archived": False
    }

    while api_url:
        try:
            # We add `verify=False` to bypass SSL certificate errors
            response = requests.get(api_url, headers=headers, params=params, verify=False, timeout=10)
            
            # Check for errors (like 404 Not Found, 403 Forbidden)
            response.raise_for_status() 
            
            projects_page = response.json()
            if not projects_page:
                if 'page' not in params: # Only print "No projects" on the first page
                    print("   No projects found.")
                break # No more projects

            for project in projects_page:
                # This is the 'group/project-name' format
                all_project_paths.append(project["path_with_namespace"])

            print(f"   Found {len(projects_page)} projects on this page...")

            # Check for the 'Link' header to find the next page
            links = response.headers.get('Link', '')
            next_url = None
            for link in links.split(','):
                if 'rel="next"' in link:
                    next_url = link.split(';')[0].strip()[1:-1] # Get the URL
                    break
            
            if next_url:
                api_url = next_url
                params = {} # The next_url contains all parameters
            else:
                api_url = None # This was the last page

        except requests.exceptions.HTTPError as err:
            print(f"   ERROR fetching group '{group_name}': {err}", file=sys.stderr)
            break # Stop trying for this group
        except requests.exceptions.RequestException as e:
            print(f"   NETWORK ERROR fetching group '{group_name}': {e}", file=sys.stderr)
            break # Stop trying for this group

# --- 4. Print the final, usable list ---
unique_paths = sorted(list(set(all_project_paths)))

print("\n\n" + "="*40)
print("--- SCRIPT FINISHED ---")
print(f"Found {len(unique_paths)} unique projects in total across all groups.")
print("\nPROJECT_PATHS = [")
for path in unique_paths:
    print(f'    "{path}",')
print("]")
