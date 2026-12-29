from pathlib import Path

ROOT = Path.cwd()

DIRECTORIES = [
    "core",
    "agents",
    "graph"
]

FILES = [
    "database/seed_leads.py",
    "core/llm.py",
    "core/scoring.py",
    "agents/researcher.py",
    "agents/proposal.py",
    "agents/follow_up.py",
    "graph/workflow.py"
    "main.py"
]


def main():
    created_dir = 0
    created_files = 0
    existing_files = 0

    for dir in DIRECTORIES:
        folder = ROOT/dir 
        if not folder.exists():
            folder.mkdir(parents=True,exist_ok=True)
            created_dir+=1

    for file in FILES:
        file_path = ROOT/file
        file_path.parent.mkdir(parents=True,exist_ok=True)

        if file_path.exists():
            existing_files+=1
            continue
        file_path.touch()
        created_files+=1

    print("\nProject structure created in the CURRENT folder.")
    print(f"Root: {ROOT.resolve()}")
    print(f"New folders: {created_dir}")
    print(f"New empty files: {created_files}")
    print(f"Existing files left unchanged: {existing_files}")


main()