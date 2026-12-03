"""Measure loop seams without changing source tempo or guessed loop locations."""
import pathlib,json,subprocess,shutil,concurrent.futures
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[2];BASE=ROOT/'resources/pal98-hd/audio';FFMPEG=shutil.which('ffmpeg');tracks=json.loads((BASE/'music-manifest.json').read_text())['tracks']
def audit(e):
 p=subprocess.run([FFMPEG,'-v','error','-i',str(BASE/e['file']),'-ar','48000','-ac','2','-f','f32le','-'],capture_output=True,check=True);a=np.frombuffer(p.stdout,'<f4').reshape(-1,2);end=min(len(a)-1,round(e['loopEnd']*48000));jump=float(np.max(np.abs(a[end-1]-a[0])));window=a[max(0,end-240):end];rms=float(np.sqrt(np.mean(window**2)));return dict(id=e['id'],loopEnd=e['loopEnd'],seamJump=jump,endWindowRms=rms,needsListening=jump>.04)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as p:result=list(p.map(audit,tracks))
report=dict(policy='Keep original MIDI loop timing. Flag sample discontinuities for listening; do not silently move musical boundaries.',tracks=result,flaggedIds=[e['id'] for e in result if e['needsListening']]);(BASE/'loop-audit.json').write_text(json.dumps(report,indent=2));print('loop seam listening flags:',report['flaggedIds'])
