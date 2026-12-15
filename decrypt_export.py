"""Decrypt a protected Chap Alma export on a trusted local machine.

Decrypted files may contain customer/order data. Keep them outside the repository.
"""
from __future__ import annotations

import argparse
from pathlib import Path

# Load the protected local .env file using the project configuration loader.
import config as _config  # noqa: F401
from security_utils import decrypt_file


def main() -> int:
    parser = argparse.ArgumentParser(description="Decrypt a Chap Alma .enc export.")
    parser.add_argument("source", type=Path, help="Encrypted .enc file")
    parser.add_argument("--output", type=Path, help="Destination path (default: remove .enc suffix)")
    parser.add_argument("--force", action="store_true", help="Allow replacing an existing destination")
    args = parser.parse_args()

    source = args.source.expanduser().resolve()
    if not source.is_file():
        parser.error("Encrypted input does not exist: " + str(source))
    if source.suffix.lower() != ".enc":
        parser.error("Input file must have the .enc extension")

    destination = args.output.expanduser().resolve() if args.output else source.with_suffix("")
    if destination == source:
        parser.error("Output path must differ from input path")
    if destination.exists() and not args.force:
        parser.error("Output already exists; choose another path or pass --force")

    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        decrypt_file(source, destination)
    except Exception as exc:
        parser.error("Decryption failed (" + type(exc).__name__ + "). Check BACKUP_ENCRYPTION_KEY.")
    print("Decrypted export written to: " + str(destination))
    print("WARNING: This file may contain personal/customer data. Store it securely.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
