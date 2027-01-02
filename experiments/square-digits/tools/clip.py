import subprocess, numpy as np
def clip(name, w, h, fps=16, start=0, secs=None, vf=''):
    c = ['ffmpeg', '-v', 'error', '-ss', str(start)] + (['-t', str(secs)] if secs else []) + ['-i', f'footage/{name}.mp4', '-vf', f'{vf + "," if vf else ""}fps={fps},scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, 'uint8').reshape(-1, h, w, 3).astype('float32') / 255
