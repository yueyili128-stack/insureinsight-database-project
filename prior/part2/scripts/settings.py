from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUT=ROOT.parent/'model';WORK=ROOT.parent/'work'
OUT.mkdir(exist_ok=True);WORK.mkdir(exist_ok=True)
