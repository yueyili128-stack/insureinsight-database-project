# Completed Azure deployment

I deployed all ten registered raw and curated lake objects to Azure Blob Storage on 16 November 2026. The private container is `insureinsight` in account `dmspartii`.

The content-addressed object prefix is `insureinsight/part2/b7df3bbc759433f8`.

## Executed route

1. I created the private container in the Azure portal.
2. With explicit authorization, I assigned the signed-in user Storage Blob Data Contributor on this container only. No storage-account or subscription-wide data role was added.
3. In an ephemeral Azure Cloud Shell session, I installed azure-storage-blob and azure-identity and used AzureCliCredential. No key or SAS was exported.
4. I downloaded the two static UCI source files again, reproduced the deterministic CSV derivatives, and transferred the original HTML/text snapshots and metadata bytes unchanged. All ten data-object hashes matched the submitted objects.json before uploading.
5. I uploaded the ten objects with overwrite disabled and SHA-256 blob metadata. I downloaded each object and checked its hash against objects.json. All passed.
6. I retained the verification receipt in evidence/cloud_deployment.json and confirmed the objects through the portal using Microsoft Entra authentication.

The uploaded scope is the six files in raw/ and four files in curated/. The metadata directory and quarantine README remain in the submitted archive. The relational schema was validated locally with embedded PostgreSQL; an Azure PostgreSQL service was not deployed in Part II.

## Reproduce from the submitted archive

The optional local route in Azure_Steps.md runs cloud/upload_and_verify.py after Azure CLI login. It includes metadata files as well as data files, so its rerun count and content prefix may differ from this ten-object deployment. An execution receipt describes its actual uploaded scope. Never treat a script or an existing container alone as proof of successful data upload.
