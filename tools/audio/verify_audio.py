"""Decode every output, verify IDs/source hashes/duration/finite samples/headroom."""
import pathlib,json,hashlib,subprocess,shutil,concurrent.futures
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[2];BASE=ROOT/'resources/pal98-hd/audio';FFMPEG=shutil.which('ffmpeg')
music=json.loads((BASE/'music-manifest.json').read_text());sfx=json.loads((BASE/'sfx-manifest.json').read_text())
def verify(pair):
 kind,e=pair;file=BASE/e['file'];original=BASE/e['original'];source=ROOT/'resources/pal98/musics'/original.name if kind=='music' else original
 assert hashlib.sha256(original.read_bytes()).hexdigest()==e['sourceSha256']
 assert hashlib.sha256(source.read_bytes()).hexdigest()==e['sourceSha256']
 assert hashlib.sha256(file.read_bytes()).hexdigest()==e['outputSha256']
 channels=2 if kind=='music' else 1
 p=subprocess.run([FFMPEG,'-v','error','-i',str(file),'-f','f32le','-ac',str(channels),'-ar','48000','-'],capture_output=True)
 if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace'))
 a=np.frombuffer(p.stdout,'<f4');assert np.isfinite(a).all();duration=len(a)/48000/channels;peak=float(np.max(np.abs(a))) if len(a) else 0
 if kind=='music':assert 0<e['loopEnd']<=duration+.01
 else:assert abs(duration-e['durationSeconds'])<.03,(e['id'],duration,e['durationSeconds'])
 return dict(kind=kind,id=e['id'],seconds=duration,decodedChannelPeak=peak,clippedSamples=int(np.count_nonzero(np.abs(a)>=1)),finite=True)
assert len(music['tracks'])==86;assert {e['id'] for e in music['tracks']}==set(range(1,88))-{29}
assert len(sfx['sounds'])==363;assert len(sfx['emptySlots'])==142;assert len({e['id'] for e in sfx['sounds']}|set(sfx['emptySlots']))==505
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as p:results=list(p.map(verify,[('music',e) for e in music['tracks']]+[('sfx',e) for e in sfx['sounds']]))
report=dict(musicTracks=86,soundEffects=363,emptySoundSlots=142,sourceHashesVerified=True,allOutputsDecoded=True,originalClippedEffects=sum(e['clippedSamples']>0 for e in sfx['sounds']),outputClippedSamples=sum(e['clippedSamples'] for e in results),maxDecodedChannelPeak=max(e['decodedChannelPeak'] for e in results),results=results)
(BASE/'verification.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2));assert report['outputClippedSamples']==0
