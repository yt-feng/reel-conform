"""Localize dialogue or conform an episode, returning only a sealed package."""
import json, os, subprocess as sp, sys, tarfile, traceback
from pathlib import Path

def run():
    top=Path.cwd()
    os.chdir(Path(os.environ['RUNNER_TEMP'])/'sequence')
    recipient,project,index=json.loads(Path('.job').read_text())
    mode=os.environ['PHASE']
    with open('work.log','wb') as log:
        def step(name,*args):
            print(name,flush=True)
            sp.run(args,stdout=log,stderr=sp.STDOUT,check=True)
        ok=False
        outputs=['speech'] if mode=='voice' else ['out']
        try:
            if mode=='voice':
                step('Preparing runtime','bash','acting/qengine.sh')
                step('Staging voice models','bash','acting/getweights.sh')
                step('Recording and checking dialogue',sys.executable,'-u',project+'/voice.py',str(index))
            elif mode=='film':
                step('Preparing performance models','bash','acting/setup.sh')
                step('Preparing alignment','curl','-fLsS','--retry','4','-o','models/lam.onnx','https://huggingface.co/enconvo/avatar-lipsync-1-onnx/resolve/main/lam-int8.onnx')
                step('Compositing and verifying',sys.executable,'-u',project+'/film.py',str(index))
            else: raise ValueError('phase')
            assert any(Path(outputs[0]).glob('*.wav' if mode=='voice' else '*.mp4'))
            ok=True
        except Exception:
            log.write(traceback.format_exc().encode())
    with sp.Popen(['age','-r',recipient,'-o',str(top/'delivery.age')],stdin=sp.PIPE) as enc:
        with tarfile.open(fileobj=enc.stdin,mode='w|') as tar:
            for name in ['work.log']+outputs:
                if Path(name).exists():tar.add(name)
        enc.stdin.close()
        if enc.wait()!=0:raise RuntimeError('package')
    if not ok:raise RuntimeError('See encrypted diagnostic.')
    print('Delivery ready',flush=True)
if __name__=='__main__':run()
