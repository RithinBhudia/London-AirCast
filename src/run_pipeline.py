import duckdb
from update_readings import update_readings
from load_updates import load_updates


def main():

    conn = duckdb.connect("data/london_aircast.duckdb")

    try:
        update_readings(conn)
        load_updates(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()