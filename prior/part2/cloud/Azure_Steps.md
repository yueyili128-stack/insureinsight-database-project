# Connect the prepared lake to your existing Azure account

The SQL target is PostgreSQL. Only the Blob data lake must be cloud-hosted for this Part II implementation. PostgreSQL deployment and model training can follow in Part III.

1. Use your existing Storage Account and a private container. Sign in locally using Azure CLI (`az login`). Do not send account keys, passwords or connection strings in chat.
2. Your identity needs Storage Blob Data Contributor or equivalent data access on that account. Subscription ownership alone may not grant Blob data access. If access was just assigned, wait for propagation before retrying.
3. In PowerShell, from this extracted project directory:

```powershell
py -m pip install -r requirements.txt
az login
py cloud/upload_and_verify.py --account YOUR_ACCOUNT_NAME --container YOUR_PRIVATE_CONTAINER
```

4. The script creates the named container if it does not exist, rejects public containers, uploads under a content-addressed prefix, and downloads every object to verify SHA-256. It does not recreate or change your Storage Account.
5. Confirm `evidence/cloud_deployment.json` says VERIFIED. Keep account/container names and object URLs as evidence; never store signed URLs or credentials.
6. Run `py scripts/build_diagrams.py` (requires Graphviz), `py scripts/build_report.py` and `py scripts/package.py` to update the report and archive. Share the evidence file if the final package should be regenerated here.
7. For visual evidence, capture the Azure container object list and one Blob properties panel showing the stored object and hash metadata. Do not include secrets in screenshots.

The prepared files alone are not proof of a cloud deployment. Until upload and checksum verification succeed, the cloud requirement remains pending.

Technical documentation: https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blob-upload-python
