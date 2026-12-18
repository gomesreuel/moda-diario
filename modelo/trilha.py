"""Trilha autoral do MODA com instrumentos amostrados (FluidR3_GM, CC BY 3.0).

Gera um baião, um xote ou um ijexá-leve conforme a semente do dia: zabumba, agogô,
triângulo, baixo acústico, violão de náilon, sanfona e flauta, com forma A-B-A,
melodia feita de um motivo que se repete e responde, reverberação e masterização.
"""
import os, subprocess
import numpy as np

SR = 44100
AQUI = os.path.dirname(os.path.abspath(__file__))
SONS = os.path.join(AQUI, 'sons')
NOMES = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B']
_cache = {}


def _amostra(inst, midi):
    """Carrega a nota mais próxima disponível e ajusta a afinação por reamostragem."""
    pasta = os.path.join(SONS, inst)
    chave = (inst, midi)
    if chave in _cache: return _cache[chave]
    notas = {}
    for f in os.listdir(pasta):
        n = f[:-4]; o = int(n[-1]); nome = n[:-1]
        notas[(o + 1) * 12 + NOMES.index(nome)] = f
    perto = min(notas, key=lambda m: abs(m - midi))
    bruto = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(pasta, notas[perto]), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                           capture_output=True, check=True).stdout
    x = np.frombuffer(bruto, np.float32).astype(np.float64)
    i0 = np.argmax(np.abs(x) > 0.005) if np.any(np.abs(x) > 0.005) else 0
    x = x[max(0, i0 - 20):]
    if perto != midi:
        r = 2 ** ((midi - perto) / 12)
        idx = np.arange(0, len(x) - 1, r)
        x = np.interp(idx, np.arange(len(x)), x)
    _cache[chave] = x
    return x


class Mix:
    def __init__(self, dur):
        self.N = int(SR * dur); self.L = np.zeros(self.N); self.R = np.zeros(self.N)

    def nota(self, inst, midi, t, dur, g=1.0, pan=0.0, rel=0.08):
        x = _amostra(inst, midi)
        n = min(len(x), int((dur + rel) * SR))
        s = x[:n].copy()
        k = int(rel * SR); fim = int(dur * SR)
        if fim < n: s[fim:] *= np.linspace(1, 0, n - fim)
        s[:64] *= np.linspace(0, 1, 64)
        i = int(t * SR)
        if i >= self.N: return
        j = min(self.N, i + n); s = s[:j - i] * g
        self.L[i:j] += s * np.sqrt((1 - pan) / 2); self.R[i:j] += s * np.sqrt((1 + pan) / 2)

    def som(self, s, t, g=1.0, pan=0.0):
        i = int(t * SR)
        if i >= self.N: return
        j = min(self.N, i + len(s)); s = s[:j - i] * g
        self.L[i:j] += s * np.sqrt((1 - pan) / 2); self.R[i:j] += s * np.sqrt((1 + pan) / 2)


def _triangulo(aberto, rng):
    d = .45 if aberto else .07
    t = np.arange(int(d * SR)) / SR
    s = sum(a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) for f, a in [(1830, .5), (3960, .8), (6420, .6), (8810, .3)])
    return s * np.exp(-t * (5 if aberto else 60)) * .25


def _reverb(L, R, seg=1.6, mix=.18, seed=1):
    rng = np.random.default_rng(seed)
    n = int(seg * SR); t = np.arange(n) / SR
    out = []
    for canal, sd in ((L, 0), (R, 1)):
        ir = rng.standard_normal(n) * np.exp(-t * 4.2)
        ir[:int(.012 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2))
        m = len(canal) + n
        w = np.fft.irfft(np.fft.rfft(canal, m) * np.fft.rfft(ir, m), m)[:len(canal)]
        out.append(canal * (1 - mix) + w * mix)
    return out


def compor(dur, seed, caminho):
    rng = np.random.default_rng(seed)
    estilo = ['baiao', 'xote', 'ijexa'][seed % 3]
    tom = [0, 2, 5, 7, 9][seed % 5]  # Dó, Ré, Fá, Sol, Lá
    bpm = {'baiao': 104, 'xote': 92, 'ijexa': 96}[estilo] + int(rng.integers(-4, 5))
    b = 60 / bpm
    # graus: I, IV, V, vi, ii (acordes em tríade, em semitons a partir do tom)
    ac = {'I': [0, 4, 7], 'IV': [5, 9, 12], 'V': [7, 11, 14], 'vi': [9, 12, 16], 'ii': [2, 5, 9], 'V7': [7, 11, 17]}
    secA = [['I', 'IV', 'V', 'I'], ['I', 'vi', 'ii', 'V7'], ['I', 'IV', 'I', 'V']][seed % 3]
    secB = ['IV', 'I', 'ii', 'V7']
    compasso = 2 * b if estilo != 'xote' else 4 * b
    ncomp = int(np.ceil(dur / compasso)) + 1
    m = Mix(dur)
    base = 48 + tom
    # motivo melódico (graus da escala maior) repetido e respondido
    escala = [0, 2, 4, 5, 7, 9, 11, 12, 14]
    ritmo = [[0, .5, .75, 1.0, 1.5], [0, .75, 1.0, 1.5], [0, .5, 1.0, 1.25, 1.5]][seed % 3]
    motivo = list(rng.choice([2, 3, 4, 5, 4, 2, 1, 0], size=len(ritmo)))
    resposta = [max(0, min(8, g + int(rng.choice([-1, 0, 1])))) for g in motivo[::-1]]
    for c in range(ncomp):
        t0 = c * compasso
        sec = secB if (c // 4) % 3 == 1 else secA
        grau = sec[c % 4]; acorde = [base + x for x in ac[grau]]
        intro = c < 2
        # percussão
        if estilo == 'baiao':
            for p, g in [(0, .9), (.75 * b, .55), (b, .7)]: m.nota('taiko_drum', 38, t0 + p, .6, g * .55)
            for p in (.5 * b, 1.5 * b): m.nota('woodblock', 76, t0 + p, .15, .18, .2)
            for s in range(8): m.som(_triangulo(s % 4 == 2, rng), t0 + s * b / 4, .5 if s % 2 else .3, .35)
        elif estilo == 'xote':
            for p, g in [(0, .9), (1.5 * b, .5), (2 * b, .8), (3.5 * b, .5)]: m.nota('taiko_drum', 38, t0 + p, .6, g * .5)
            for s in range(8): m.som(_triangulo(s % 2 == 1, rng), t0 + s * b / 2, .4, .35)
        else:  # ijexá leve: agogô em toque contínuo
            for p, n in [(0, 72), (.5 * b, 72), (1.0 * b, 67), (1.5 * b, 72), (1.75 * b, 67)]: m.nota('agogo', n, t0 + p, .25, .22, -.3)
            for p, g in [(0, .7), (b, .5), (1.5 * b, .5)]: m.nota('taiko_drum', 40, t0 + p, .5, g * .45)
        # baixo
        for p, d in ([(0, .7 * b), (.75 * b, .25 * b), (b, .9 * b)] if estilo != 'xote' else [(0, 1.4 * b), (2 * b, 1.4 * b)]):
            nt = acorde[0] - 12 if p == 0 or estilo == 'xote' else acorde[2] - 12
            m.nota('acoustic_bass', nt - 12 if nt > 52 else nt, t0 + p, d, .75)
        # violão de náilon: dedilhado
        passos = 4 if estilo != 'xote' else 8
        for s in range(passos):
            nt = [acorde[0], acorde[2], acorde[1] + 12, acorde[2]][s % 4]
            m.nota('acoustic_guitar_nylon', nt, t0 + s * b / 2, b * .9, .32, -.35)
        if intro: continue
        # sanfona: melodia (motivo na 1ª metade da frase, resposta na 2ª)
        frase = motivo if (c % 4) < 2 else resposta
        topo = base + 12 + (5 if (c // 4) % 3 == 1 else 0)
        for k, (p, g) in enumerate(zip(ritmo, frase)):
            prox = ritmo[k + 1] if k + 1 < len(ritmo) else (2.0 if estilo != 'xote' else 4.0)
            nt = topo + escala[g]
            # aproxima a nota final do acorde
            if k == len(ritmo) - 1: nt = min(acorde, key=lambda a: abs(a + 12 - nt)) + 12
            m.nota('accordion', nt, t0 + p * b, (prox - p) * b * .95, .36, .25)
            if (c // 4) % 3 == 1 and k % 2 == 0: m.nota('flute', nt + 12, t0 + p * b, (prox - p) * b, .16, .45)
        # cama de cordas, discreta
        for nt in acorde: m.nota('string_ensemble_1', nt, t0, compasso, .05, 0)
    L, R = _reverb(m.L, m.R, seed=seed)
    st = np.stack([L, R], 1)
    fi, fo = int(.4 * SR), int(2.2 * SR)
    env = np.ones(m.N); env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
    st *= env[:, None]; st /= max(1e-9, np.abs(st).max()) / .9
    bruto = caminho + '.raw.wav'
    import scipy.io.wavfile as wf
    wf.write(bruto, SR, (st * 32767).astype(np.int16))
    # masterização: EQ suave, compressão e loudness de -16 LUFS (bom para Instagram)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', bruto, '-af',
                    'highpass=f=45,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=1.5,'
                    'acompressor=threshold=-18dB:ratio=2.5:attack=15:release=200:makeup=2,loudnorm=I=-16:TP=-1.5:LRA=9',
                    '-ar', str(SR), caminho], check=True)
    os.remove(bruto)
    return estilo
