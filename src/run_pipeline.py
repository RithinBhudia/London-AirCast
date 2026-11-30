import duckdb
from update_readings import update_readings
from load_updates import load_updates

import logging
from logging_config import setup_logging
from update_readings import update_readings
from load_updates import load_updates

from validate_data import validate_data


def main():
    setup_logging()

    logging.info("Pipeline started")

    conn = duckdb.connect("data/london_aircast.duckdb")

    try:
        update_readings(conn)
        load_updates(conn)

        validate_data(conn)

        logging.info("Pipeline completed successfully")


    except Exception:
        logging.exception("Pipeline failed")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()