"""Run as a continuous worker, or use --once from an external scheduler."""
from pathlib import Path
import sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from insureinsight.db import Database
from insureinsight.worker import tick,loop
parser=argparse.ArgumentParser();parser.add_argument('--once',action='store_true');args=parser.parse_args();db=Database()
if args.once:tick(db)
else:loop(db)
