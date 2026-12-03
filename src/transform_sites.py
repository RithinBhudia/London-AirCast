from pathlib import Path
import pandas as pd
import json
import requests

#sites = ["MY1", "BG1", # The originals
#        "HR1", "BL0", "HK6", "HG1", "HG4", "LH0", "BX1", "GN5",
#        "CR9", "WAC", "LB4", "WAA", "HI0"]



# Find all stations that have monitored NO2
with open("data/raw/site_species.json", "r") as file:
    species_data = json.load(file)

no2_sites = set()

for site in species_data["Sites"]["Site"]:
    monitored_species = site.get("Species", [])

    if isinstance(monitored_species, dict):
        monitored_species = [monitored_species]

    if any(specie.get("@SpeciesCode") == "NO2"
           for specie in monitored_species):
        
        no2_sites.add(site["@SiteCode"])

print(f"Found {len(no2_sites)} NO2 monitoring stations")





species = "NO2"


def get_sites():
    with open("data/raw/sites.json", "r") as file:
        data = json.load(file)

    data_sites_site = data["Sites"]["Site"]

    rows = []

    for site in data_sites_site:
        if site["@SiteCode"] not in no2_sites:
            continue

        rows.append({"site_code" : site["@SiteCode"],
                    "site_name" : site["@SiteName"],
                    "site_type" : site["@SiteType"],
                    "latitude" : site["@Latitude"],
                    "longitude" : site["@Longitude"],
                    "local_authority" : site["@LocalAuthorityName"],
                    "local_authority_code" : site["@LocalAuthorityCode"],
                    "date_opened" : site["@DateOpened"],
                    "date_closed" : site["@DateClosed"]})
        
    return pd.DataFrame(rows)


if __name__ == "__main__":
    print(get_sites())




