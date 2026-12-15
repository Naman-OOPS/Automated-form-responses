import json
import random
import sys
import time
import requests
import config

RESPONSES_FILE = "responses.json"


def load_data(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: '{path}' not found. Generate it first using your LLM.")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in '{path}': {e}")
        sys.exit(1)


def run() -> None:
    data = load_data(RESPONSES_FILE)
    form_url = data.get("form_url", "")
    total_pages = data.get("total_pages", 1)
    all_submissions = data.get("responses", [])

    if not form_url.endswith("/formResponse") or not all_submissions:
        print("Error: Check 'form_url' and ensure 'responses' list is not empty.")
        sys.exit(1)

    # Respect NUM_RESPONSES from config.py without exceeding available JSON entries
    limit = getattr(config, "NUM_RESPONSES", len(all_submissions))
    delay_range = getattr(config, "DELAY_RANGE", (0.5, 2.0))
    submissions = all_submissions[:limit]

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            " (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Referer": form_url.replace("/formResponse", "/viewform"),
    }

    session = requests.Session()
    total = len(submissions)
    success_count = 0

    print(
        f"Submitting {total} of {len(all_submissions)} available responses"
        f" from '{RESPONSES_FILE}'...\n"
    )

    for idx, entry_data in enumerate(submissions, start=1):
        payload = dict(entry_data)
        if total_pages > 1:
            payload["pageHistory"] = ",".join(str(i) for i in range(total_pages))

        try:
            response = session.post(
                form_url, data=payload, headers=headers, timeout=10
            )
            if response.status_code == 200:
                success_count += 1
                print(f"[{idx}/{total}] Submitted successfully.")
            else:
                print(f"[{idx}/{total}] Failed with HTTP {response.status_code}.")
                if response.status_code in (401, 403):
                    print("Stopping: Form restricts unauthenticated submissions.")
                    break
        except requests.RequestException as e:
            print(f"[{idx}/{total}] Network error: {e}")

        if idx < total:
            time.sleep(random.uniform(*delay_range))

    print(f"\nFinished: {success_count}/{total} responses recorded.")


if __name__ == "__main__":
    run()