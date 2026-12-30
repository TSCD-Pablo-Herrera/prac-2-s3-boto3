import sys

import boto3


def _get_params():
    args = sys.argv[1:]
    target_bucket = None
    captured_prefixes = []
    i = 0
    while i < len(args):
        if args[i] == "--bucket" and i + 1 < len(args):
            target_bucket = args[i + 1]
            i += 1
        elif args[i] == "--prefix":
            i += 1
            while i < len(args) and not args[i].startswith("--"):
                captured_prefixes.append(args[i])
                i += 1
            continue
        i += 1

    if not target_bucket or not captured_prefixes:
        raise ValueError("Error: --bucket flag must be specified with at least one --prefix value.")

    return target_bucket, captured_prefixes


def execute_version_purge():
    bucket_name, raw_prefixes = _get_params()
    s3_client = boto3.client("s3")
    s3_resource = boto3.resource("s3")
    bucket = s3_resource.Bucket(bucket_name)
    normalized_paths = [f"{prefix.strip('/')}/" for prefix in raw_prefixes]

    s3_client.head_bucket(Bucket=bucket_name)

    delete_group = []
    preserve_group = []

    for version in bucket.object_versions.all():
        if version.object_key.startswith(tuple(normalized_paths)):
            delete_group.append(version)
        else:
            preserve_group.append(version)

    print(f"\n[TARGET BUCKET]: s3://{bucket_name}")
    print(f"\n--- DELETING ({len(delete_group)} versions) ---")
    for version in delete_group:
        print(f"  X {version.object_key}")

    print(f"\n--- PRESERVING ({len(preserve_group)} versions) ---")
    for version in preserve_group:
        print(f"  V {version.object_key}")

    confirmation = input(f"\nWrite the exact name of the bucket to confirm the purge: ")
    if confirmation != bucket_name:
        sys.exit("Aborted and safely cancelled. No files were deleted.")

    print("\nStarting mass deletion of versions...")
    for prefix in normalized_paths:
        bucket.object_versions.filter(Prefix=prefix).delete()

    print("Versions deleted successfully!")


if __name__ == "__main__":
    execute_version_purge()
