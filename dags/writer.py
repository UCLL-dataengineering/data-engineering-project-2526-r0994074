from pathlib import Path

import pyarrow.parquet as pq


class Writer:
    def __init__(self, output_dir):
        self.output_dir = Path(output_dir)

    def write(self, table, file_name="processed_taxi_data.parquet"):
        self.output_dir.mkdir(parents=True, exist_ok=True)
        output_path = self.output_dir / file_name
        pq.write_table(table, output_path)
        print(f"[WRITER] Wrote Parquet file: {output_path}")
        return str(output_path)
