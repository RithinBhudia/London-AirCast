import duckdb
from prefect import flow, task, get_run_logger
from run_pipeline import main as run_pipeline


@task(name = "check NO2 stations")
def count_stations():

    with duckdb.connect(
        "data/london_aircast.duckdb",
        read_only = True,
    ) as conn:

        station_num = conn.execute("""
SELECT COUNT(DISTINCT site_code)

FROM analytics.readings
WHERE species_code = 'NO2'
""").fetchone()[0]

    logger = get_run_logger()
    logger.info(f"Stations with NO2 data: {station_num}")

    return station_num



@flow(name = "London Aircast - Prefect flow")
def aircast_flow():
    count_stations()




if __name__ == "__main__":
    aircast_flow()