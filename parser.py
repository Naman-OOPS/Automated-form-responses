import json
import re
import sys
import requests


def extract_schema(
    viewform_url: str, output_file: str = "schema.json"
) -> None:
    """Fetches a public Google Form and saves its question schema to JSON."""
    if "/formResponse" in viewform_url:
        viewform_url = viewform_url.replace("/formResponse", "/viewform")

    print(f"Fetching form structure from: {viewform_url}\n")
    try:
        response = requests.get(viewform_url, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Error fetching form: {e}")
        sys.exit(1)

    match = re.search(
        r"var FB_PUBLIC_LOAD_DATA_\s*=\s*(\[.*?\]);\s*</script>",
        response.text,
        re.DOTALL,
    )
    if not match:
        print("Could not parse form data. Ensure the form is public.")
        sys.exit(1)

    try:
        raw_data = json.loads(match.group(1))
        questions = raw_data[1][1]
    except (json.JSONDecodeError, IndexError, TypeError):
        print("Unexpected form schema structure.")
        sys.exit(1)

    schema = {
        "form_url": viewform_url.replace("/viewform", "/formResponse"),
        "total_pages": 1,
        "questions": [],
    }

    for q in questions:
        if not q or len(q) < 5 or not q[4]:
            continue

        title = q[1] or "Untitled Question"
        q_type = q[3]  # 0/1 = Text, 2 = Multiple Choice, 3 = Dropdown, 4 = Checkboxes
        entry_info = q[4][0]
        entry_id = f"entry.{entry_info[0]}"

        raw_options = (
            entry_info[1] if len(entry_info) > 1 and entry_info[1] else []
        )
        options = [opt[0] for opt in raw_options if opt and opt[0] != ""]

        schema["questions"].append({
            "entry_id": entry_id,
            "question": title,
            "type": "checkbox" if q_type == 4 else ("choice" if options else "text"),
            "allowed_options": options if options else "Any realistic text string",
        })

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2, ensure_ascii=False)

    print(f"Saved form schema to '{output_file}'.")


if __name__ == "__main__":
    url = input("Paste your Google Form link (/viewform): ").strip()
    if url:
        extract_schema(url)
    else:
        print("No URL provided.")