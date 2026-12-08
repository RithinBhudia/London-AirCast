import duckdb
from prefect import flow, task, get_run_logger
from run_pipeline import main as run_pipeline


# run pipeline as a prefect task
@task(name="Run London AirCast Pipeline",
      retries=2,
      retry_delay_seconds=60)
def execute_pipeline():
    run_pipeline()


# define the Prefect flow
@flow(name="London AirCast Pipeline")
def aircast_flow():
    execute_pipeline()



# daily morning schedule
if __name__ == "__main__":
    aircast_flow.serve(name="morning-no2-updates",
                       cron="0 7 * * *",
                       pause_on_shutdown=True)