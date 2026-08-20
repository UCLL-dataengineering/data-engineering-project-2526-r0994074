import pyarrow.parquet as pq
import pyarrow as pa
import numpy as np
import pyarrow.compute as pc

table = pq.read_table("./data/yellow_tripdata_2025-01.parquet")

print(table.schema)

"""
first_five = table.slice(0, 5)
print(first_five.to_pandas()) """

# print(table["tolls_amount"].unique())
# print(table.num_rows)
# Check how many rows are 0 in passenger_count
""" num = 500
nine_passengers = pc.equal(table["fare_amount"], num)
nine_count = pc.sum(nine_passengers).as_py()
print(f"Number of rows with {num} passengers: {nine_count}") """

""" condMin = pc.greater_equal(table["trip_distance"], 90)
# condMax = pc.less_equal(table["trip_distance"], 200)
# valid_distance = pc.and_(condMin, condMax)
# valid_distance_count = pc.sum(valid_distance).as_py()
# cleaned_table = table.filter(valid_distance)
valid_distance_count = pc.sum(condMin).as_py()
print(f"Number of rows with valid trip distance: {valid_distance_count}")
 """
# zero_distance = pc.greater(table["trip_distance"], 100)
# zero_trips = table.filter(zero_distance)
""" zero_fares = zero_trips["fare_amount"]
fare_dist = pc.value_counts(zero_fares)
fare_table = pa.Table.from_arrays(
    [fare_dist.field("values"), fare_dist.field("counts")],
    names=["fare_amount", "count"],
)
sorted_fares = fare_table.sort_by([("count", "descending")])
sorted_fares = sorted_fares.filter(pc.greater_equal(sorted_fares["fare_amount"], 0))
print(sorted_fares.slice(0, 10).to_pandas()) """
