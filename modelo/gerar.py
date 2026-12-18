"""Gera a peça do dia do MODA: card quadrado (JPEG) e reel 9:16 (MP4 com música autoral).

Uso:  python3 modelo/gerar.py pautas/AAAA-MM-DD.json
Saída: publicacoes/AAAA-MM-DD/card.jpg, reel.mp4, capa.jpg e legenda.txt
"""
import json, os, subprocess, sys, urllib.parse
import numpy as np, scipy.io.wavfile as wf
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trilha

AQUI = os.path.dirname(os.path.abspath(__file__))
FPS = 30


def musica(dur, seed, caminho):
    """Trilha autoral em baião: zabumba, triângulo, baixo, viola e sanfona (síntese)."""
    SR = 44100; N = int(SR * dur); out = np.zeros((N, 2)); rng = np.random.default_rng(seed)

    def add(sig, t, g=1, pan=0):
        i = int(t * SR)
        if i >= N: return
        j = min(N, i + len(sig)); s = sig[:j - i] * g
        out[i:j, 0] += s * (1 - pan); out[i:j, 1] += s * (1 + pan)

    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    cache = {}

    def pl(m, d=1.0):
        if (m, d) not in cache:
            n = int(SR * d); p = max(2, int(SR / hz(m))); buf = rng.uniform(-1, 1, p); y = np.zeros(n)
            for k in range(n):
                y[k] = buf[k % p]; buf[k % p] = .995 * .5 * (buf[k % p] + buf[(k + 1) % p])
            cache[(m, d)] = y * np.exp(-np.arange(n) / SR * 2.5)
        return cache[(m, d)]

    tons = [[[55, 59, 62], [53, 57, 60], [48, 52, 55], [50, 54, 57]],
            [[57, 60, 64], [55, 59, 62], [53, 57, 60], [52, 56, 59]],
            [[50, 54, 57], [48, 52, 55], [55, 59, 62], [57, 61, 64]]]
    prog = tons[seed % 3]
    bpm = 104 + seed % 12; b = 60 / bpm; bar = 2 * b
    tt = np.arange(int(.35 * SR)) / SR
    zab = np.sin(2 * np.pi * np.cumsum(55 + 60 * np.exp(-tt * 25)) / SR) * np.exp(-tt * 8)
    t2 = np.arange(int(.5 * SR)) / SR
    tri = np.sin(2 * np.pi * 5200 * t2) + .6 * np.sin(2 * np.pi * 7400 * t2)
    tri_c = tri[:int(.05 * SR)] * np.exp(-np.arange(int(.05 * SR)) / SR * 90); tri_o = tri * np.exp(-t2 * 7)
    escala = [0, 2, 4, 5, 7, 9, 10, 12]
    mel = [prog[0][0] + 12 + escala[int(x)] for x in rng.integers(0, 8, 32)]
    t = 0; k = 0
    while t < dur - .5:
        ch = prog[k % 4]
        for pos, g in [(0, .9), (.75 * b, .6), (1.0 * b, .5)]: add(zab, t + pos, g * .6)
        for s in range(8): add(tri_o if s in (2, 6) else tri_c, t + s * b / 4, .07 if s in (2, 6) else .04, .3)
        add(pl(ch[0] - 12), t, .45); add(pl(ch[0] - 5, .8), t + .75 * b, .25); add(pl(ch[0] - 12, .8), t + b, .3)
        if k >= 1:
            for pos in (.5 * b, 1.5 * b):
                for j, m in enumerate(ch): add(pl(m + 12, .7), t + pos + j * .012, .13, -.3)
        if k >= 2:
            for s in range(4):
                m = mel[((k - 2) * 4 + s) % len(mel)]; n = int(b / 2 * SR * 1.6); x = np.arange(n) / SR
                ph = 2 * np.pi * np.cumsum(hz(m) * (1 + .004 * np.sin(2 * np.pi * 5.5 * x))) / SR
                w = (np.sign(np.sin(ph)) * .3 + np.sin(ph) * .6 + .25 * np.sin(2 * ph)) * np.minimum(1, np.minimum(x / .015, (n / SR - x) / .06))
                add(w, t + s * b / 2, .09, .25)
        t += bar; k += 1
    out /= np.abs(out).max() / .85
    fi, fo = int(.3 * SR), int(2 * SR); env = np.ones(N); env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
    wf.write(caminho, SR, (out * env[:, None] * 32767).astype(np.int16))


def main(pauta):
    D = json.load(open(pauta, encoding='utf-8'))
    raiz = os.path.dirname(AQUI)
    dest = os.path.join(raiz, 'publicacoes', D['data']); os.makedirs(dest, exist_ok=True)
    q = urllib.parse.quote(json.dumps(D, ensure_ascii=False))
    base = 'file://' + os.path.join(AQUI, 'peca.html')
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={'width': 1080, 'height': 1080})
        erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
        pg.goto(f'{base}?m=card&d={q}'); pg.wait_for_function('window.READY'); pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(dest, 'card.jpg'), type='jpeg', quality=92)
        pg = br.new_page(viewport={'width': 1080, 'height': 1920}); pg.on('pageerror', lambda e: erros.append(str(e)))
        pg.goto(f'{base}?m=reel&d={q}'); pg.wait_for_function('window.READY'); pg.wait_for_timeout(200)
        dur = pg.evaluate('window.DUR'); n = round(dur * FPS)
        tmp = os.path.join(dest, 'video.tmp.mp4')
        ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-',
                               '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for f in range(n):
            pg.evaluate(f'draw({f / FPS})'); ff.stdin.write(pg.screenshot(type='jpeg', quality=92))
            if f == int(1.2 * FPS): pg.screenshot(path=os.path.join(dest, 'capa.jpg'), type='jpeg', quality=90)
        ff.stdin.close(); assert ff.wait() == 0
        br.close()
    if erros: raise SystemExit('Erro na página: ' + '; '.join(erros))
    wav = os.path.join(dest, 'musica.wav')
    trilha.compor(dur, int(D['data'].replace('-', '')), wav)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', tmp, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k',
                    '-shortest', '-movflags', '+faststart', os.path.join(dest, 'reel.mp4')], check=True)
    os.remove(tmp); os.remove(wav)
    leg = D['legenda'].strip() + '\n\n' + D.get('hashtags', '').strip()
    open(os.path.join(dest, 'legenda.txt'), 'w', encoding='utf-8').write(leg)
    print(dest, f'{dur:.1f}s')


if __name__ == '__main__':
    main(sys.argv[1])
