"""Preserve PAL98 MIDI/WAV inputs and IDs; render sampled music + conservative SFX.
Run with bundled Python (numpy) after vendor/audio prerequisites are downloaded.
All outputs are project-local; originals are never rewritten. Re-runs reuse outputs.
"""
import argparse, concurrent.futures, hashlib, json, math, pathlib, shutil, struct, subprocess, wave
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[2]
OUT=ROOT/'resources/pal98-hd/audio'; SRC=ROOT/'resources/pal98'; VENDOR=ROOT/'vendor/audio'
FFMPEG=shutil.which('ffmpeg')
def sha(b): return hashlib.sha256(b).hexdigest()
def run(args):
 p=subprocess.run([str(a) for a in args],capture_output=True,text=True,encoding='utf-8',errors='replace')
 if p.returncode:raise RuntimeError(p.stderr[-2000:])
 return p.stderr+p.stdout
def vlq(b,p):
 n=0
 for _ in range(4):
  c=b[p];p+=1;n=n*128+(c&127)
  if not c&128:return n,p
 raise ValueError('Bad VLQ')
def midi_info(b):
 if b[:4]!=b'MThd':raise ValueError('Not MIDI')
 size,fmt,tracks,division=struct.unpack_from('>IHHH',b,4)
 if division&0x8000 or fmt==2:raise ValueError('Unsupported SMPTE/format2')
 p=8+size; tempos=[(0,500000)];end_tick=0;programs=set();notes=0;markers=[]
 for track in range(tracks):
  if b[p:p+4]!=b'MTrk':raise ValueError('MTrk missing')
  length=struct.unpack_from('>I',b,p+4)[0];p+=8;end=p+length;tick=0;running=None
  while p<end:
   delta,p=vlq(b,p);tick+=delta;status=b[p]
   if status<128:
    if running is None:raise ValueError('Missing running status')
    status=running
   else:p+=1
   if status==255:
    kind=b[p];p+=1;n,p=vlq(b,p);data=b[p:p+n];p+=n
    if kind==81:tempos.append((tick,int.from_bytes(data,'big')))
    if kind in (6,7):markers.append({'tick':tick,'text':data.decode('latin1')})
   elif status in (240,247):n,p=vlq(b,p);p+=n;running=None
   else:
    running=status;kind=status&240;n=1 if kind in (192,208) else 2
    if kind==192:programs.add((status&15,b[p]))
    if kind==144 and b[p+1]>0:notes+=1
    p+=n
  end_tick=max(end_tick,tick)
 last=0;tempo=500000;seconds=0
 for tick,value in sorted(tempos,key=lambda x:x[0]):
  seconds+=(tick-last)*tempo/division/1000000;last=tick;tempo=value
 seconds+=(end_tick-last)*tempo/division/1000000
 return dict(format=fmt,tracks=tracks,ticksPerQuarter=division,endTick=end_tick,durationSeconds=seconds,noteOnCount=notes,programChanges=[list(p) for p in sorted(programs)],markers=markers)
def wav_info(path):
 with wave.open(str(path),'rb') as w:
  channels,sw,sr,n=w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes();raw=w.readframes(n)
 if sw==1:a=(np.frombuffer(raw,np.uint8).astype(np.float64)-128)/128
 elif sw==2:a=np.frombuffer(raw,'<i2').astype(np.float64)/32768
 else:raise ValueError(f'Unexpected WAV depth {sw}')
 peak=float(np.max(np.abs(a))) if len(a) else 0;rms=float(np.sqrt(np.mean(a*a))) if len(a) else 0
 return dict(channels=channels,bits=sw*8,sampleRate=sr,frames=n,durationSeconds=n/sr,peak=peak,rms=rms,dc=float(np.mean(a)) if len(a) else 0,clippedSamples=int(np.count_nonzero(np.abs(a)>=.999)))
def decoded_peak(path):
 p=subprocess.run([FFMPEG,'-v','error','-i',str(path),'-f','f32le','-ar','48000','-'],capture_output=True)
 if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace'))
 a=np.frombuffer(p.stdout,'<f4');return float(np.max(np.abs(a))) if len(a) else 0
def script_refs():
 b=(SRC/'sss.mkf').read_bytes();offsets=struct.unpack_from('<6I',b);data=b[offsets[4]:offsets[5]];music=[];sound=[]
 for i in range(0,len(data)-7,8):
  op,a,c,d=struct.unpack_from('<4H',data,i)
  if op in (0x43,0x45):music.append(dict(script=i//8,opcode=op,id=a,loop=c!=1 if op==0x43 else True))
  if op==0x47:sound.append(dict(script=i//8,id=a))
 return {'music':music,'sound':sound}
def music_one(f):
 ident=int(f.stem);dest=OUT/'music'/f'{ident:03d}.ogg';original=OUT/'original-midi'/f.name
 shutil.copy2(f,original);b=f.read_bytes();info=midi_info(b)
 record=dict(id=ident,sourceSha256=sha(b),original=f'original-midi/{f.name}',file=f'music/{ident:03d}.ogg',**info,loopStart=0,loopEnd=info['durationSeconds'],loopPolicy='Original engine whole-MIDI replay; use engine loop flag, not unconditional looping.')
 cached=OUT/'metadata'/f'music-{ident:03d}.json'
 if dest.exists() and cached.exists():return json.loads(cached.read_text())
 synth=next((VENDOR/'fluidsynth').rglob('fluidsynth.exe'));font=VENDOR/'GeneralUser-GS.sf2';wav=OUT/'work'/f'{ident:03d}.wav'
 log=run([synth,'-ni','-r','48000','-g','0.35','-o','synth.polyphony=512','-o','synth.reverb.active=1','-o','synth.reverb.room-size=0.25','-o','synth.reverb.level=0.18','-o','synth.chorus.active=0','-T','wav','-O','s16','-F',wav,font,f])
 (OUT/'metadata'/f'music-{ident:03d}.render.log').write_text(log,encoding='utf-8')
 measurement=run([FFMPEG,'-hide_banner','-i',wav,'-af','loudnorm=I=-18:TP=-1.5:LRA=50:print_format=json','-f','null','-'])
 start=measurement.rfind('{');measured=json.loads(measurement[start:measurement.rfind('}')+1]);lufs=float(measured['input_i']);tp=float(measured['input_tp']);gain=min(-18-lufs,-1.8-tp,12) if math.isfinite(lufs) and math.isfinite(tp) else 0
 # Fixed gain preserves MIDI's expressive dynamics; no dynamic compressor.
 run([FFMPEG,'-v','error','-y','-i',wav,'-af',f'volume={gain:.5f}dB','-ar','48000','-c:a','libvorbis','-q:a','6','-metadata',f'LOOPSTART=0','-metadata',f'LOOPEND={round(info["durationSeconds"]*48000)}',dest])
 record.update(renderer='FluidSynth 2.6.2 / GeneralUser GS 2.0.3',sampleRate=48000,renderedDuration=wav_info(wav)['durationSeconds'],gainDb=gain,sourceRenderLufs=lufs,sourceRenderTruePeakDb=tp,soundfontSha256=sha(font.read_bytes()),outputSha256=sha(dest.read_bytes()))
 cached.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8');wav.unlink();print('music',ident,round(info['durationSeconds'],2),flush=True);return record
def sound_one(item):
 ident,b=item;original=OUT/'original-sfx'/f'{ident:03d}.wav';dest=OUT/'sfx'/f'{ident:03d}.ogg';cached=OUT/'metadata'/f'sfx-{ident:03d}.json'
 if dest.exists() and cached.exists():
  previous=json.loads(cached.read_text())
  if previous.get('processingVersion')==2:return previous
 original.write_bytes(b);info=wav_info(original);peak=info['peak'];gain=min(3,20*math.log10(.7/peak)) if peak else 0
 # Very conservative stationary hiss reduction only for low-bit PCM. No trim,
 # stretch or pitch change; original WAV remains available for exact comparison.
 filters=['highpass=f=15']
 if info['bits']==8:filters+=['afftdn=nr=3:nf=-48:tn=0']
 filters += ['aresample=48000',f'volume={gain:.5f}dB','alimiter=limit=0.85:level=0:latency=1']
 safety=0
 for attempt in range(4):
  applied=filters+[f'volume={safety:.5f}dB']
  run([FFMPEG,'-v','error','-y','-i',original,'-af',','.join(applied),'-ar','48000','-c:a','libvorbis','-q:a','5',dest]);peakout=decoded_peak(dest)
  if peakout<=.9:break
  safety+=20*math.log10(.84/peakout)
 else:raise RuntimeError(f'Cannot obtain codec headroom: sound {ident}')
 record=dict(id=ident,processingVersion=2,sourceSha256=sha(b),original=f'original-sfx/{ident:03d}.wav',file=f'sfx/{ident:03d}.ogg',**info,gainDb=gain,codecSafetyGainDb=safety,decodedPeak=peakout,processing=applied,outputSha256=sha(dest.read_bytes()),qualityClaim='Conservative restoration of original recording, not newly recorded high-definition audio')
 cached.write_text(json.dumps(record,indent=2),encoding='utf-8');return record
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--kind',choices=['all','music','sfx'],default='all');ap.add_argument('--workers',type=int,default=3);ap.add_argument('--limit',type=int,default=0);args=ap.parse_args()
 for name in ['music','original-midi','original-sfx','sfx','metadata','work']: (OUT/name).mkdir(parents=True,exist_ok=True)
 refs=script_refs();(OUT/'script-audio-refs.json').write_text(json.dumps(refs,indent=2))
 if args.kind in ('music','all'):
  files=sorted((SRC/'musics').glob('*.mid'));files=files[:args.limit] if args.limit else files
  with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:result=list(pool.map(music_one,files))
  (OUT/'music-manifest.json').write_text(json.dumps(dict(tracks=result,missingSourceIds=[29],mapping='MIDI_Play(iNumRIX) reads Musics/%03d.mid; script 0x43 sets track and loop, 0x45 sets battle track',loopFlagSource='script.c 0x43 operand[1] != 1'),indent=2))
 if args.kind in ('sfx','all'):
  b=(SRC/'sounds.mkf').read_bytes();n=struct.unpack_from('<I',b)[0]//4-1;ofs=struct.unpack_from('<'+str(n+1)+'I',b);items=[(i,b[ofs[i]:ofs[i+1]]) for i in range(n) if ofs[i+1]>ofs[i]];empty=[i for i in range(n) if ofs[i+1]==ofs[i]]
  if args.limit:items=items[:args.limit]
  with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:result=list(pool.map(sound_one,items))
  (OUT/'sfx-manifest.json').write_text(json.dumps(dict(sounds=result,emptySlots=empty,totalSlots=n,mapping='SOUND_Play reads chunk iSoundNum; preserve zero-based MKF chunk ID'),indent=2))
 print('DONE',args.kind,flush=True)
if __name__=='__main__':main()
