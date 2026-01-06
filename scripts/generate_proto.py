#!/usr/bin/env python3
"""Generate gRPC Python stubs from proto files."""

import subprocess
import sys
from pathlib import Path

def generate_proto_stubs() -> None:
    """Generate Python gRPC stubs from proto files."""
    project_root = Path(__file__).parent.parent
    proto_dir = project_root / "src" / "fraud_model_serving" / "grpc" / "proto"
    generated_dir = project_root / "src" / "fraud_model_serving" / "grpc" / "generated"

    # Create generated directory if needed
    generated_dir.mkdir(parents=True, exist_ok=True)

    # Create __init__.py in generated directory
    (generated_dir / "__init__.py").touch(exist_ok=True)

    # Find proto files
    proto_files = list(proto_dir.glob("*.proto"))

    if not proto_files:
        print(f"No proto files found in {proto_dir}")
        sys.exit(1)

    print(f"Found {len(proto_files)} proto file(s)")

    # Generate stubs for each proto file
    for proto_file in proto_files:
        print(f"Generating stubs for {proto_file.name}...")

        cmd = [
            sys.executable,
            "-m",
            "grpc_tools.protoc",
            f"--proto_path={proto_dir}",
            f"--python_out={generated_dir}",
            f"--grpc_python_out={generated_dir}",
            str(proto_file),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            print(f"Error generating stubs for {proto_file.name}:")
            print(result.stderr)
            sys.exit(1)

        print(f"  ✓ Generated {proto_file.stem}_pb2.py")
        print(f"  ✓ Generated {proto_file.stem}_pb2_grpc.py")

    print("\n✅ All stubs generated successfully!")
    print(f"Output directory: {generated_dir}")


if __name__ == "__main__":
    generate_proto_stubs()
