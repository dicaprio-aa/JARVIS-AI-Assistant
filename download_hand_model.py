from pathlib import Path
from urllib.request import urlopen
import shutil
import sys
root=Path(__file__).resolve().parent
folder=root/'models'
folder.mkdir(exist_ok=True)
model=folder/'hand_landmarker.task'
if model.is_file() and model.stat().st_size > 100000:
    print('Hand tracking model is already installed.'); sys.exit(0)
url='https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'
tmp=folder/'hand_landmarker.task.download'
try:
    print('Downloading the hand tracking model...')
    with urlopen(url,timeout=120) as source, tmp.open('wb') as out: shutil.copyfileobj(source,out)
    if tmp.stat().st_size < 100000: raise ValueError('Download is incomplete')
    tmp.replace(model)
    print('Hand tracking model installed.')
except Exception as e:
    tmp.unlink(missing_ok=True)
    print('Download failed:',e); sys.exit(1)
