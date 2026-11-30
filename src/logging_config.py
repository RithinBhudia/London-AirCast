import logging
from pathlib import Path



def setup_logging():

    # create folder called logs
    Path("logs").mkdir(exist_ok = True)

    logging.basicConfig(
        level = logging.INFO,
        format = "%(asctime)s | %(levelname)s | %(message)s",
        handlers = [
            logging.FileHandler("logs/pipeline.log"),
            logging.StreamHandler()
        ]
    )


# returns something like this:

# 2026-11-30 13:33:31,706 | INFO | Pipeline started
# 2026-11-30 13:33:31,902 | INFO | gettingBG1 NO2 readings from 2026-11-28 to 2026-12-01
# 2026-11-30 13:33:31,902 | INFO | gettingMY1 NO2 readings from 2026-11-28 to 2026-12-01
# 2026-11-30 13:33:32,654 | INFO | Saved update file: BG1_NO2_20261130T133332Z.json
# 2026-11-30 13:33:33,059 | INFO | Saved update file: MY1_NO2_20261130T133333Z.json
# 2026-11-30 13:33:33,129 | INFO | Rows before update: 51100
# 2026-11-30 13:33:33,130 | INFO | Rows after update 51112:
# 2026-11-30 13:33:33,130 | INFO | New rows inserted: 12