"""Upload the actual lake to an existing private Azure container and verify bytes.

Authenticate locally with az login. No account keys or connection strings are used.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,re

def main():
 from azure.identity import DefaultAzureCredential
 from azure.storage.blob import BlobServiceClient,ContentSettings
 from azure.core.exceptions import ResourceExistsError
 ap=argparse.ArgumentParser();ap.add_argument('--account',required=True);ap.add_argument('--container',required=True)
 args=ap.parse_args()
 if not re.fullmatch(r'[a-z0-9]{3,24}',args.account):raise ValueError('Invalid storage account name')
 if not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{1,61}[a-z0-9])',args.container):raise ValueError('Invalid container name')
 root=Path(__file__).resolve().parents[1];lake=root/'data_lake'
 base=f'https://{args.account}.blob.core.windows.net'
 service=BlobServiceClient(base,credential=DefaultAzureCredential())
 container=service.get_container_client(args.container)
 try:container.create_container()
 except ResourceExistsError:pass
 if container.get_container_properties().get('public_access'):raise RuntimeError('Use a private container; public access is enabled')
 files=sorted(p for p in lake.rglob('*') if p.is_file() and p.name!='cloud_deployment.json')
 manifest=[]
 # Content-addressed prefix prevents raw overwrites; same content is idempotent.
 batch_hash=hashlib.sha256(''.join(str(p.relative_to(lake))+hashlib.sha256(p.read_bytes()).hexdigest() for p in files).encode()).hexdigest()[:16]
 prefix=f'insureinsight/part2/{batch_hash}'
 types={'.json':'application/json','.csv':'text/csv','.zip':'application/zip','.html':'text/html','.txt':'text/plain'}
 for p in files:
  data=p.read_bytes();sha=hashlib.sha256(data).hexdigest();key=prefix+'/'+p.relative_to(lake).as_posix()
  blob=container.get_blob_client(key)
  try:blob.upload_blob(data,overwrite=False,metadata={'sha256':sha},content_settings=ContentSettings(content_type=types.get(p.suffix,'application/octet-stream')))
  except ResourceExistsError:pass
  actual=hashlib.sha256(blob.download_blob().readall()).hexdigest()
  if actual!=sha:raise RuntimeError('Checksum mismatch: '+key)
  manifest.append(dict(local_path=p.relative_to(lake).as_posix(),blob_key=key,uri=blob.url,bytes=len(data),sha256=sha,verified=True))
 result=dict(status='VERIFIED',verified_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),account=args.account,container=args.container,prefix=prefix,verified_objects=len(manifest),objects=manifest,authentication='Microsoft Entra ID via DefaultAzureCredential',public_access=False)
 (root/'evidence/cloud_deployment.json').write_text(json.dumps(result,indent=2))
 print(f'VERIFIED: {len(manifest)} objects uploaded and downloaded with matching SHA-256.')
 print('Evidence saved to evidence/cloud_deployment.json. Rebuild the report and ZIP to include the verified deployment.')
if __name__=='__main__':main()
