"""Additional checks of the actual encoded audio, caption coverage and local assets."""
import hashlib
import json
import math
import subprocess
import wave
import numpy as np
from PIL import Image
from audit import ROOT, t, cfg, video, fingerprint, probe, rect
from scienceframe.production import chunks, srt_time, RATE


def pcm(path):
    with wave.open(str(path)) as f:
        assert (f.getframerate(), f.getnchannels(), f.getsampwidth()) == (RATE, 1, 2)
        return np.frombuffer(f.readframes(f.getnframes()), '<i2')


def decode(path, loop=False):
    command=['ffmpeg','-v','error','-xerror']
    if loop:
        command+=['-stream_loop','-1']
    command+=['-i',str(path),'-af','asetpts=N/SR/TB','-t',str(t['duration']),'-map','0:a:0','-ac','2','-ar',str(RATE),'-f','f32le','-']
    return np.frombuffer(subprocess.check_output(command),'<f4').reshape((-1,2))


def inspect():
    streams={stream['codec_type']:stream for stream in probe(video)['streams']}
    v, audio=streams['video'],streams['audio']
    voice=pcm(ROOT/'voice.wav')
    song=ROOT/cfg['bgm']
    sha=hashlib.sha256(song.read_bytes()).hexdigest()
    assert sha=='0cc0dcf8be2717dd0b5ae935e3dfeda7c0aca71edf424ad73d3df3f5120ecdea'
    assert RATE%t['fps']==0 and len(voice)==t['frames']*RATE//t['fps']
    assert cfg['tts_voice']==t['voice']=='zh-CN-YunjianNeural' and cfg['tts_rate']==t['rate']=='+5%'
    assert cfg['voice_gain_db']==1 and cfg['bgm_volume']==.7
    assert v['pix_fmt']=='yuv420p' and 'crf=18.0' in video.read_bytes().decode('latin1')
    assert math.isclose(float(audio['duration']),t['duration'],abs_tol=.025)
    assert rect is None and (v['width'],v['height'])==(1920,1080)
    original=ROOT.parent/'stellar-distance'
    assert (ROOT/'voice.wav').read_bytes()==(original/'voice.wav').read_bytes()
    assert (ROOT/'captions.srt').read_bytes()==(original/'captions.srt').read_bytes()
    def aac_digest(mp4):
        audio_bytes=subprocess.check_output(['ffmpeg','-loglevel','error','-i',mp4,'-map','0:a','-c:a','copy','-f','adts','-'])
        return hashlib.sha256(audio_bytes).hexdigest()
    audio_hash=aac_digest(video)
    assert audio_hash==aac_digest(next((original/'output').glob('*.mp4')))
    with Image.open(ROOT/'output/cover-3x4.png') as cover:
        assert cover.size==(1200,1600)
        cover.verify()
    parts=(ROOT/'captions.srt').read_text().strip().split('\n\n')
    ix=0
    for cue in t['rows'][1:]:
        original=pcm(ROOT/'voice_segments'/(cue['id']+'.wav'))
        begin=cue['start_frame']*RATE//t['fps']
        end=cue['end_frame']*RATE//t['fps']
        assert np.array_equal(original,voice[begin:begin+len(original)])
        assert not voice[begin+len(original):end].any() and np.max(abs(original.astype(float)))>100
        assert abs((cue['speech_end_frame']-cue['start_frame'])*RATE/t['fps']-len(original))<=RATE/t['fps']/2
        text=chunks(cue['narration'])
        group=parts[ix:ix+len(text)]
        assert ''.join(part.splitlines()[2] for part in group)==cue['narration']
        assert group[0].splitlines()[1].startswith(srt_time(begin/RATE))
        assert group[-1].splitlines()[1].endswith(srt_time(cue['speech_end_frame']/t['fps']))
        ix+=len(text)
    assert ix==len(parts)
    mix=decode(video)
    music=decode(song,True)
    # Infer the two gains from the final AAC stream using the original unscaled
    # stereo and mono sources. Allow codec noise and peak limiting.
    assert len(mix)==len(music)==len(voice)
    gains=[]
    for start in range(0,len(voice),15*RATE):
        end=min(start+15*RATE,len(voice))
        if end-start<RATE:continue
        design=np.column_stack([voice[start:end:12].astype(float)/32768.,music[start:end:12].mean(1)])
        target=mix[start:end:12].mean(1)
        gains.append(np.linalg.lstsq(design,target,rcond=None)[0])
    bounds=np.asarray(gains)
    info=dict(aac_matches_original=True,aac_sha256=audio_hash,srt_and_voice_match=True,revision=fingerprint(ROOT,cfg,t),mp4_sha256=hashlib.sha256(video.read_bytes()).hexdigest(),
              width=int(v['width']),height=int(v['height']),fps=v['avg_frame_rate'],frames=int(v['nb_frames']),
              crf=cfg['crf'],codec=v['codec_name'],pixel_format=v['pix_fmt'],video_bps=int(v['bit_rate']),
              duration_s=float(v['duration']),audio_duration_s=float(audio['duration']),audio_codec=audio['codec_name'],
              audio_bps=int(audio['bit_rate']),sample_rate=int(audio['sample_rate']),channels=int(audio['channels']),
              voice=cfg['tts_voice'],rate=cfg['tts_rate'],original_takes=len(t['rows'])-1,
              srt_cues=ix,bgm_sha256=sha,voice_gain_db=cfg['voice_gain_db'],bgm_gain=cfg['bgm_volume'],
              aac_peak_dbfs=20*math.log10(float(np.max(abs(mix)))),
              estimated_voice_gain_db_range=(20*np.log10([bounds[:,0].min(),bounds[:,0].max()])).tolist(),
              estimated_bgm_gain_range=[float(bounds[:,1].min()),float(bounds[:,1].max())],
              gain_estimate_windows=len(gains))
    print(json.dumps(info,indent=2,ensure_ascii=False))
    assert np.max(abs(bounds-[10**.05,.7]))<.025 and info['aac_peak_dbfs']<0.
    (ROOT/'output/delivery-check.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':
    inspect()
