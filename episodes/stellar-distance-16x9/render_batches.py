"""Schedule independent standard SF render segments after reviewing this version's preview.
No alternate renderer or projection. SF build validates, reuses and assembles the results.
"""
import argparse,json,os,subprocess,sys,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]))
from scienceframe.project import read_project,read_timeline,fingerprint
from scienceframe.production import frame_count,validate
from scienceframe import hybrid_backend,cli

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--preview-reviewed',action='store_true',required=True)
    cli.add_argument('--workers',type=int,default=3)
    args=cli.parse_args()
    p,cfg=read_project(ROOT)
    tl=read_timeline(p,cfg)
    validate(p,cfg,tl)
    sig=fingerprint(p,cfg,tl)
    if sig!=json.loads((p/'.work/preview.json').read_text())['revision']:
        raise RuntimeError('rerun preview and review before rendering')
    base=p/'.work'/'segments'/sig
    base.mkdir(parents=True,exist_ok=True)
    def segment(start):
        end=min(start+cfg['segment_frames'],tl['frames'])
        path=base/f'{start:07}-{end:07}.mp4'
        if frame_count(path)==end-start:return
        tmp=path.with_suffix('.part.mp4')
        print('start',start,end,flush=True)
        env=dict(os.environ,SCIENCEFRAME_ENCODE_THREADS='2')
        with path.with_suffix('.log').open('w') as log:
            subprocess.run([sys.executable,__file__,'_segment',sig,str(start),str(end),str(tmp)],
                            stdout=log,stderr=subprocess.STDOUT,env=env,check=True)
        if frame_count(tmp)!=end-start:raise RuntimeError(path)
        tmp.replace(path)
        print('finished',start,end,flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(segment,range(0,tl['frames'],cfg['segment_frames'])))
    subprocess.run([sys.executable,str(p/'landscape.py'),'build','--preview-reviewed'],check=True)

def capture_segment(revision, *args):
    """Keep the exact matrices used in this render for the projection audit."""
    export = hybrid_backend.export_jobs
    def record(*params,**kwargs):
        manifest=export(*params,**kwargs)
        folder=ROOT/'.work'/'matrices'/revision
        folder.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(manifest,folder/(args[0]+'.json'))
        return manifest
    hybrid_backend.export_jobs=record
    cli.main(['_segment',str(ROOT),*args])

if __name__=='__main__':
    if sys.argv[1:2]==['_segment']:capture_segment(*sys.argv[2:])
    else:main()
