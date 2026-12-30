from datetime import datetime, timezone
import sys

import boto3


def _capture_parameters() -> dict:
    args = sys.argv[1:]
    config = {"bucket": None, "prefix": ""}
    for i in range(len(args)):
        if args[i] == "--bucket" and i + 1 < len(args):
            config["bucket"] = args[i + 1]
        elif args[i] == "--prefix" and i + 1 < len(args):
            config["prefix"] = args[i + 1]
    if not config["bucket"]:
        raise ValueError("The --bucket parameter is required.")
    return config


def execute_process():
    cfg = _capture_parameters()
    s3_client = boto3.client("s3")
    destination = f"{cfg['prefix'].strip('/')}/" if cfg['prefix'] else ""
    current_utc = datetime.now(timezone.utc)

    year = current_utc.strftime("%Y")
    month = current_utc.strftime("%m")
    day = current_utc.strftime("%d")

    subpath = f"year={year}/month={month}/day={day}"
    category = "sensors"

    raw_records = ["1,1727733600,val:42", "2,1727733600,val:99"]
    raw_csv = "id,timestamp,raw_payload\n" + "\n".join(raw_records) + "\n"

    clean_lines = []
    collected_values = []

    for item in raw_records:
        record_id, timestamp, content = item.split(",")
        numeric_value = float(content.split(":")[1])
        iso_time = datetime.fromtimestamp(int(timestamp), timezone.utc).isoformat()
        clean_lines.append(f"{record_id},{iso_time},{numeric_value}")
        collected_values.append(numeric_value)

    clean_csv = "id,timestamp,sensor_value\n" + "\n".join(clean_lines) + "\n"

    average = sum(collected_values) / len(collected_values) if collected_values else 0.0
    kpi_csv = (
        "year,month,day,avg_sensor_value,total_readings\n"
        f"{year},{month},{day},{average:.2f},{len(collected_values)}\n"
    )

    file_map = {
        "raw": f"{destination}raw/{category}/{subpath}/raw_data.csv",
        "trusted": f"{destination}trusted/{category}/{subpath}/clean_data.csv",
        "analytics": f"{destination}analytics/{category}/{subpath}/aggregated_kpis.csv",
    }

    content_map = {"raw": raw_csv, "trusted": clean_csv, "analytics": kpi_csv}

    print("\n--- PHASE 1: UPLOAD LAYERS TO S3 ---")
    for layer, s3_path in file_map.items():
        s3_client.put_object(Bucket=cfg["bucket"], Key=s3_path, Body=content_map[layer].encode("utf-8"), ContentType="text/csv")
        print(f"Uploaded successfully -> [{layer}] s3://{cfg['bucket']}/{s3_path}")

    print("\n--- PHASE 2: PREFIX VERIFICATION ---")
    for layer in file_map.keys():
        print(f"\nExploring layer: '{layer}/'")
        result = s3_client.list_objects_v2(Bucket=cfg["bucket"], Prefix=f"{destination}{layer}/")
        for item in result.get("Contents", []):
            print(f" * Found: {item['Key']}")


if __name__ == "__main__":
    execute_process()
