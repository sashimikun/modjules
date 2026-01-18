import urllib.request
import urllib.error
import json
import os
import sys

# Configuration
API_KEY = os.environ.get("JULES_API_KEY")
BASE_URL = "https://jules.googleapis.com/v1alpha"
SOURCE_OWNER = "sashimikun"
SOURCE_REPO = "agent-browser"
SOURCE_BRANCH = "main"

# Top 5 Issues identified
ISSUES = [
    {
        "title": "Tag release commits",
        "prompt": """The release workflow is missing a step to tag commits when a release is created. This makes it hard to trace releases back to commits.

Plan:
1. Analyze `.github/workflows` to find the release workflow.
2. Add a step to `git tag` the current commit with the release version.
3. Push the tag to the remote.
"""
    },
    {
        "title": "Fix --headed and --cdp conflict",
        "prompt": """Users report that `--headed` and `--cdp` flags cannot be used together. This limits debugging capabilities when using CDP.

Plan:
1. Locate the argument parsing logic in the CLI package.
2. Identify why these flags are mutually exclusive in the code.
3. Refactor the browser launch logic to allow both flags if possible, ensuring the browser launches in headed mode while still exposing CDP.
"""
    },
    {
        "title": "Support Camoufox",
        "prompt": """Add support for 'Camoufox' as a custom browser to enhance anti-detection capabilities.

Plan:
1. Locate the browser selection/launching module.
2. Add 'camoufox' to the list of supported browsers.
3. Implement the specific launch arguments and path resolution for Camoufox.
"""
    },
    {
        "title": "Implement close-all sessions",
        "prompt": """Users need a way to close all active sessions at once.

Plan:
1. Identify the Session Manager or state handling logic.
2. Implement a `closeAll` or `cleanup` function that iterates through all active sessions and terminates them.
3. Expose this functionality via the CLI command `agent-browser close-all`.
"""
    },
    {
        "title": "Fix relative file paths bug",
        "prompt": """Relative file paths passed to the CLI are resolving relative to the daemon's working directory instead of the CLI's.

Plan:
1. Find the code handling file path arguments in the CLI.
2. Convert relative paths to absolute paths using the CLI's current working directory before sending the request to the daemon.
3. Verify that file operations now use the correct path.
"""
    }
]

def make_request(url, method="GET", data=None, headers=None):
    if headers is None:
        headers = {}

    headers["X-Goog-Api-Key"] = API_KEY
    headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, method=method, headers=headers)

    if data:
        json_data = json.dumps(data).encode("utf-8")
        req.data = json_data

    try:
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code}: {e.reason}")
        print(e.read().decode("utf-8"))
        raise
    except urllib.error.URLError as e:
        print(f"URL Error: {e.reason}")
        raise

def get_source_resource(owner, repo):
    print(f"Resolving source for {owner}/{repo}...")
    url = f"{BASE_URL}/sources/github/{owner}/{repo}"
    try:
        data = make_request(url)
        print(f"Found source: {data['name']}")
        return data['name']
    except Exception as e:
        print(f"Failed to resolve source: {e}")
        return None

def create_session(prompt, source_resource, title):
    print(f"Creating session for: {title}")
    url = f"{BASE_URL}/sessions"

    payload = {
        "prompt": prompt,
        "sourceContext": {
            "source": source_resource,
            "githubRepoContext": {
                "startingBranch": SOURCE_BRANCH
            }
        },
        "automationMode": "AUTO_CREATE_PR"
    }

    try:
        data = make_request(url, method="POST", data=payload)
        print(f"Session created successfully! Session ID: {data.get('name')}") # 'name' usually contains the full resource name/ID
        return data
    except Exception as e:
        print(f"Failed to create session: {e}")
        return None

def main():
    print("Starting Jules Trigger Script...")

    if not API_KEY:
        print("Error: JULES_API_KEY environment variable is not set.")
        sys.exit(1)

    # 1. Get Source Resource Name
    source_resource = get_source_resource(SOURCE_OWNER, SOURCE_REPO)
    if not source_resource:
        print("Could not resolve source. Exiting.")
        sys.exit(1)

    # 2. Iterate through issues and create sessions
    for issue in ISSUES:
        print("-" * 50)
        create_session(issue["prompt"], source_resource, issue["title"])

    print("-" * 50)
    print("Done.")

if __name__ == "__main__":
    main()
