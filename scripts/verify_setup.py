#!/usr/bin/env python3
"""Verify project setup and dependencies."""

import sys
from pathlib import Path
import subprocess


def check_file(path: str, required: bool = True) -> bool:
    """Check if file exists."""
    p = Path(path)
    exists = p.exists()
    status = "✅" if exists else "❌"
    req = "(required)" if required else "(optional)"
    print(f"  {status} {p} {req}")
    return exists


def check_dir(path: str, required: bool = True) -> bool:
    """Check if directory exists."""
    p = Path(path)
    exists = p.is_dir()
    status = "✅" if exists else "❌"
    req = "(required)" if required else "(optional)"
    print(f"  {status} {p}/ {req}")
    return exists


def check_module(module_name: str) -> bool:
    """Check if Python module can be imported."""
    try:
        __import__(module_name)
        print(f"  ✅ {module_name}")
        return True
    except ImportError:
        print(f"  ❌ {module_name} (not installed)")
        return False


def main():
    """Run verification checks."""
    print("=" * 60)
    print("PROJECT VERIFICATION")
    print("=" * 60)

    all_good = True

    # Check project structure
    print("\n📁 Project Structure:")
    structure_checks = [
        ("src/fraud_model_serving", True),
        ("src/fraud_model_serving/grpc", True),
        ("src/fraud_model_serving/grpc/proto", True),
        ("src/fraud_model_serving/model", True),
        ("src/fraud_model_serving/model/graphsage", True),
        ("src/fraud_model_serving/model/explain", True),
        ("src/fraud_model_serving/utils", True),
        ("tests", True),
        ("scripts", True),
        ("docs", True),
        ("models", False),  # Optional, will have files after training
    ]

    for path, required in structure_checks:
        if not check_dir(path, required):
            if required:
                all_good = False

    # Check key files
    print("\n📄 Key Files:")
    file_checks = [
        ("src/fraud_model_serving/__init__.py", True),
        ("src/fraud_model_serving/main.py", True),
        ("src/fraud_model_serving/config.py", True),
        ("src/fraud_model_serving/logging.py", True),
        ("src/fraud_model_serving/metrics.py", True),
        ("src/fraud_model_serving/grpc/proto/model.proto", True),
        ("src/fraud_model_serving/grpc/server.py", True),
        ("src/fraud_model_serving/grpc/interceptors.py", True),
        ("src/fraud_model_serving/model/registry.py", True),
        ("src/fraud_model_serving/model/graphsage/net.py", True),
        ("src/fraud_model_serving/model/graphsage/preprocessor.py", True),
        ("src/fraud_model_serving/model/graphsage/infer.py", True),
        ("src/fraud_model_serving/model/explain/simple.py", True),
        ("src/fraud_model_serving/utils/validation.py", True),
        ("tests/test_grpc_predict.py", True),
        ("tests/test_preprocessor.py", True),
        ("tests/test_registry.py", True),
        ("pyproject.toml", True),
        ("README.md", True),
        ("Dockerfile", True),
        ("docker-compose.yml", True),
        ("Makefile", True),
        ("LICENSE", True),
    ]

    for path, required in file_checks:
        if not check_file(path, required):
            if required:
                all_good = False

    # Check Python dependencies
    print("\n🐍 Python Dependencies:")
    deps = [
        "grpc",
        "grpc_tools",
        "protobuf",
        "torch",
        "torch_geometric",
        "pydantic",
        "pydantic_settings",
        "prometheus_client",
        "structlog",
        "numpy",
    ]

    for dep in deps:
        if not check_module(dep):
            all_good = False

    # Check generated files
    print("\n🔨 Generated Files:")
    generated_files = [
        ("src/fraud_model_serving/grpc/generated/__init__.py", False),
        ("src/fraud_model_serving/grpc/generated/model_pb2.py", False),
        ("src/fraud_model_serving/grpc/generated/model_pb2_grpc.py", False),
    ]

    for path, required in generated_files:
        check_file(path, required)

    # Check model files
    print("\n🤖 Model Files:")
    models = list(Path("models").glob("*.pth")) if Path("models").exists() else []
    if models:
        for model in models:
            print(f"  ✅ {model}")
    else:
        print("  ⚠️  No model files found (run: python scripts/create_mock_model.py)")

    # Summary
    print("\n" + "=" * 60)
    if all_good:
        print("✅ ALL REQUIRED CHECKS PASSED!")
        print("\nNext steps:")
        print("  1. Install dependencies: make install")
        print("  2. Generate gRPC stubs: make generate-proto")
        print("  3. Create mock model: make create-mock-model")
        print("  4. Run tests: make test")
        print("  5. Start service: make run")
        print("\nSee docs/QUICKSTART.md for detailed instructions.")
        return 0
    else:
        print("❌ SOME REQUIRED CHECKS FAILED!")
        print("\nPlease check the missing files above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
