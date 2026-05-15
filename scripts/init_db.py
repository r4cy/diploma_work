"""Run database migrations."""
import asyncio
import subprocess
import sys


def main() -> None:
    print("Running Alembic migrations...")
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        capture_output=False,
    )
    if result.returncode != 0:
        print("Migration failed!")
        sys.exit(1)
    print("Migrations applied successfully.")


if __name__ == "__main__":
    main()
