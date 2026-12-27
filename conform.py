"""Reel assembly with an absolute camera clock and independent stream checks."""
import json, os, shutil, subprocess as sp, sys, tarfile
from pathlib import Path
import imageio_ffmpeg

def camera_check():
    shots=json.loads(Path('shots.json').read_text())
    edl=json.loads(Path('edl.json').read_text())
    t=0.
    for shot in shots:
        assert abs(shot['t0']-t)<1e-4 and shot['t1']>shot['t0']
        t=shot['t1']
        keyframes=shot.get('times',[])
        if keyframes:
            assert abs(keyframes[0]-shot['t0'])<1e-4 and abs(keyframes[-1]-t)<1e-4
            assert all(a<b for a,b in zip(keyframes,keyframes[1:]))
    assert abs(edl[-1]['out']-t)<1e-4
    assert len(list(Path('takes').glob('*.jpg')))==sum(len(s.get('times',[])) for s in shots)
    return t

def master_check(duration):
    files=list(Path('out').glob('*.mp4'))
    assert len(files)==1
    path=files[0]
    data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))
    video,audio=data['streams']
    assert video['codec_name']=='h264' and audio['codec_name']=='aac'
    assert video['width']==1080 and video['height']==1920 and video['r_frame_rate']=='24/1'
    assert int(video['nb_frames'])==round(duration*24)
    assert all(abs(duration-float(track['duration']))<.045 for track in (video,audio))
    for ext in ('.jpg','.srt'):assert path.with_suffix(ext).stat().st_size>0
    with open('proof/SHA256SUMS','w') as out:
        sp.run(['sha256sum',str(path)],stdout=out,check=True)

def main():
    home=Path.cwd()
    os.chdir(Path(os.environ['RUNNER_TEMP'])/'sequence')
    recipient,project,index=json.loads(Path('.job').read_text())
    Path('tools').mkdir()
    Path('tools/ffmpeg').symlink_to(imageio_ffmpeg.get_ffmpeg_exe())
    os.environ['PATH']=str(Path('tools').absolute())+os.pathsep+os.environ['PATH']
    ok=False
    with open('work.log','wb') as log:
        try:
            duration=camera_check()
            for message,step in [('Mastering dialogue and music','mix'),('Conforming frames and titles','cinema'),('Checking decoded picture and sound','inspect_print')]:
                print(message,flush=True)
                sp.run([sys.executable,'-u',f'{project}/{step}.py',str(index)],stdout=log,stderr=sp.STDOUT,check=True)
            master_check(duration)
            ok=True
        except Exception:
            import traceback
            log.write(traceback.format_exc().encode())
    names=['out','proof','work.log'] if ok else ['work.log']
    # No private key is needed on the worker. Only ciphertext leaves this directory.
    with sp.Popen(['age','-r',recipient,'-o',str(home/'delivery.age')],stdin=sp.PIPE) as enc:
        with tarfile.open(fileobj=enc.stdin,mode='w|') as tar:
            for name in names:tar.add(name)
        enc.stdin.close()
        if enc.wait()!=0:raise RuntimeError('packaging')
    if not ok:raise RuntimeError('Conform failed. See the encrypted diagnostic.')
    print('Master checks passed',flush=True)

if __name__=='__main__':main()
