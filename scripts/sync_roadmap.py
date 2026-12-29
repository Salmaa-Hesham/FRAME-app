"""Refresh the standalone checklist from DEVOPS_ROADMAP.md using only Python's standard library."""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "DEVOPS_ROADMAP.md"
DESTINATION = ROOT / "frontend" / "public" / "roadmap.html"


def main():
    stages = []
    extras = []
    current = None
    extra = None

    for line in SOURCE.read_text(encoding="utf-8").splitlines():
        stage = re.fullmatch(r"## Stage (\d+): (.+)", line)
        task = re.fullmatch(r"- \[([ xX])\] (.+)", line)
        if stage:
            current = {"number": int(stage[1]), "title": stage[2], "target": "", "tasks": [], "notes": []}
            stages.append(current)
            extra = None
        elif line.startswith("## "):
            current = None
            extra = None
            if line in ("## Keep for later", "## Course access and references"):
                extra = {"title": line[3:], "paragraphs": [], "items": []}
                extras.append(extra)
        elif current is not None and task:
            digest = hashlib.sha256(task[2].encode("utf-8")).hexdigest()[:12]
            current["tasks"].append({"id": f"s{current['number']}-{digest}", "text": task[2], "done": task[1].lower() == "x"})
        elif current is not None and line.startswith("Target: "):
            current["target"] = line.removeprefix("Target: ")
        elif current is not None and line.strip():
            current["notes"].append(line)
        elif extra is not None and line.startswith("- "):
            extra["items"].append(line[2:])
        elif extra is not None and line.strip():
            extra["paragraphs"].append(line)

    tasks = [task for stage in stages for task in stage["tasks"]]
    if not stages or not tasks or len({task["id"] for task in tasks}) != len(tasks):
        raise ValueError("The roadmap must contain stages with unique task IDs.")

    payload = json.dumps({"stages": stages, "extras": extras}, ensure_ascii=True, indent=2).replace("<", "\\u003c")
    page = DESTINATION.read_text(encoding="utf-8")
    pattern = r'(<script id="roadmap-data" type="application/json">).*?(</script>)'
    page, replacements = re.subn(pattern, lambda match: f"{match[1]}\n{payload}\n{match[2]}", page, flags=re.DOTALL)
    if replacements != 1:
        raise ValueError("Expected exactly one roadmap-data block in roadmap.html.")
    DESTINATION.write_text(page, encoding="utf-8", newline="\n")
    print(f"Updated {DESTINATION.relative_to(ROOT)}: {len(stages)} stages, {len(tasks)} tasks.")


if __name__ == "__main__":
    main()
