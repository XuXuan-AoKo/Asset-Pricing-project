"""Resume independent R jobs after the corresponding portfolio checkpoint is ready."""
from concurrent.futures import ThreadPoolExecutor
import subprocess, os, time
from panel import *
def run(i):
    d=CACHE/f'g{i:02}'
    for attempt in range(100):
        if (d/'verified').exists(): break
        time.sleep(3)
    else:
        print(f'{i}: portfolio checkpoint missing',flush=True);return False
    log=CACHE/f'logs/fit_{i:02}.log'
    with log.open('a') as f:
        p=subprocess.run([os.environ['AP_RSCRIPT'],'--vanilla','src/cross_sections/fit.R',str(i)],cwd=ROOT,
                 env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1'),stdout=f,stderr=f)
    print(i,p.returncode,flush=True);return p.returncode==0
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=int(os.environ.get('AP_BATCH','7'))) as ex:
        ok=list(ex.map(run,[16,*[i for i in range(1,37) if i!=16]]))
    if not all(ok):raise SystemExit(1)
