from datetime import datetime
from pathlib import Path

from airflow.decorators import dag, task

from processor import TaxiProcessor
from reader import Reader
from validator import TaxiValidator
from writer import Writer

MANDATORY_COLUMNS = [
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "passenger_count",
    "trip_distance",
    "PULocationID",
    "DOLocationID",
    "payment_type",
    "fare_amount",
    "total_amount",
]

NON_MANDATORY_COLUMNS = [
    "tip_amount",
    "tolls_amount",
    "extra",
    "airport_fee",
    "congestion_surcharge",
    "cbd_congestion_fee",
    "store_and_fwd_flag",
    "RatecodeID",
]


def resolve_input_path():
    airflow_path = Path("/opt/airflow/data/yellow_tripdata_2025-01.parquet")
    if airflow_path.exists():
        return str(airflow_path)

    return str(
        Path(__file__).resolve().parents[1] / "data" / "yellow_tripdata_2025-01.parquet"
    )


def resolve_output_dir():
    airflow_path = Path("/opt/airflow/output")
    if airflow_path.exists():
        return str(airflow_path)

    return str(Path(__file__).resolve().parents[1] / "output")


@dag(
    dag_id="taxi_datapipeline",
    start_date=datetime(2025, 1, 1),
    schedule=None,
    catchup=False,
    tags=["taxi", "parquet", "etl"],
)
def taxi_datapipeline():
    @task
    def validate_data():
        input_path = resolve_input_path()
        reader = Reader(input_path)
        table = reader.read()

        if table is None:
            raise ValueError("Failed to read input parquet file.")

        validator = TaxiValidator(
            mandatory=MANDATORY_COLUMNS,
            non_mandatory=NON_MANDATORY_COLUMNS,
            target_year=2025,
            target_month=1,
        )
        validator.validate(table)
        return input_path

    @task
    def process_and_write(input_path):
        reader = Reader(input_path)
        table = reader.read()

        if table is None:
            raise ValueError("Failed to read input parquet file for processing.")

        processor = TaxiProcessor(mandatory=MANDATORY_COLUMNS)
        processed_table = processor.process(table)
        writer = Writer(resolve_output_dir())
        return writer.write(processed_table)

    process_and_write(validate_data())


taxi_datapipeline()
