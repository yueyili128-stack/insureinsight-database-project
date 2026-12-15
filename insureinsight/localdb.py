"""Linux development PostgreSQL, restricted to loopback; use a secured server otherwise."""
from pathlib import Path
import subprocess,time,os
from contextlib import contextmanager
import psycopg
from .config import RUNTIME
@contextmanager
def local_postgres(port=55435):
 import pgserver
 binary=Path(pgserver.__file__).parent/'pginstall/bin';folder=RUNTIME/'postgres';folder.parent.mkdir(parents=True,exist_ok=True)
 if not folder.exists():subprocess.run([str(binary/'initdb'),'-D',str(folder),'-U','agent','--auth=trust'],check=True,capture_output=True)
 log=(RUNTIME/'postgres.log').open('a');process=subprocess.Popen([str(binary/'postgres'),'-D',str(folder),'-h','127.0.0.1','-p',str(port),'-c','unix_socket_directories='],stdout=log,stderr=log)
 try:
  for _ in range(100):
   if process.poll() is not None:raise RuntimeError('Local PostgreSQL failed; check runtime/postgres.log or choose another port')
   try:
    with psycopg.connect(f'host=127.0.0.1 port={port} user=agent dbname=postgres'):break
   except psycopg.OperationalError:time.sleep(.1)
  else:raise RuntimeError('PostgreSQL startup timed out')
  yield f'postgresql+psycopg://agent@127.0.0.1:{port}/postgres'
 finally:
  process.terminate();process.wait(timeout=20);log.close()
