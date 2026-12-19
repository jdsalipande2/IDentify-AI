import subprocess
import sys

test_files = [
    "test_confidence_service.py",
    "test_database.py",
    "test_field_applicability_service.py",
    "test_field_extraction_service.py",
    "test_field_storage_service.py",
    "test_field_validation_service.py",
    "test_image_service.py",
    "test_processing_service.py",
    "test_record_review_service.py",
    "test_record_service.py",
    "test_review_service.py",
    "test_verification_service.py",
    "test_ocr_service.py",
]

passed = []
failed = []

for test_file in test_files:
    print(f"\nRunning {test_file}...", flush=True)

    import os
    from pathlib import Path

    env = os.environ.copy()

    env["IDENTIFY_AI_DATABASE"] = str(
        Path(__file__).resolve().parent / "test_identify_ai.db"
    )

    env["IDENTIFY_AI_UPLOAD_DIR"] = str(
        Path(__file__).resolve().parent / "test_uploads"
    )

    result = subprocess.run(
        [sys.executable, test_file],
        capture_output=True,
        text=True,
        env=env,
    )

    if result.returncode == 0:
        passed.append(test_file)
        print("PASSED")
        if result.stdout:
            print(result.stdout.strip())
    else:
        failed.append(test_file)
        print("FAILED")
        if result.stdout:
            print(result.stdout.strip())
        if result.stderr:
            print(result.stderr.strip())

print("\n========== TEST SUMMARY ==========")
print(f"Passed: {len(passed)}")
print(f"Failed: {len(failed)}")

if failed:
    print("\nFailed test files:")
    for test_file in failed:
        print(f"- {test_file}")

    sys.exit(1)

print("\nAll test scripts passed!")