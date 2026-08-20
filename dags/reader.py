import pyarrow.parquet as pq


class Reader:
    def __init__(self, file_path):
        self.file_path = file_path
        self.column_aliases = {"Airport_fee": "airport_fee"}

    def read(self):
        try:
            table = pq.read_table(self.file_path)
            table = self.normalize_columns(table)
            print(f"[READER] Successfully read Parquet file: {self.file_path}")
            return table
        except Exception as e:
            print(f"[READER] Error reading Parquet file: {e}")
            return None

    def normalize_columns(self, table):
        rename_map = {
            source: target
            for source, target in self.column_aliases.items()
            if source in table.column_names and target not in table.column_names
        }

        if rename_map:
            table = table.rename_columns(
                [rename_map.get(col, col) for col in table.column_names]
            )

        return table
