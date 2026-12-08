
import os
from pathlib import Path

from azure.identity import AzureCliCredential
from azure.storage.blob import BlobServiceClient



def upload_raw_file(file_path, folder = "readings"):

    file_path = Path(file_path)

    # Get the storage account from environment
    account = os.environ["AZURE_STORAGE_ACCOUNT"]

    account_url = (f"https://{account}.blob.core.windows.net")

    # Authenticate using Azure credentials
    credential = AzureCliCredential()

    # connect to azure blob Storage
    service = BlobServiceClient(account_url = account_url,
                                credential = credential)

    # get container and blob name
    blob_name = f"{folder}/{file_path.name}"

    blob = service.get_blob_client(container = "raw-readings",
                                   blob = blob_name)

    # Upload the JSON file
    with open(file_path, "rb") as data:
        blob.upload_blob(data, overwrite=True)

    print(f"Uploaded to Azure: {blob_name}")


if __name__ == "__main__":

    # Test with one existing historical file
    file_path = next(Path("data/raw/readings").glob("*_NO2_*.json"),None)

    if file_path is None:
        raise FileNotFoundError("No historical NO2 JSON files found")

    upload_raw_file(file_path)
