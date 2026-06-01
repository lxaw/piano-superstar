"""
Chord Reading Test  –  retro colorful PC style
===============================================
Practice modes:  Fingering · Ear Training · Staff Reading
Theory quizzes:  Chord->Notes · Intervals->Type · Root->Degree
                 Keyboard->Name · Inversion · Diatonic

Controls – practice:   SPACE reveal/next  R replay  T notes  ←/→ prev/next  M/Esc menu
Controls – quiz:       1/2/3/4 answer     SPACE/→ next       M/Esc menu
Global:                F fullscreen        Q quit
"""

import os, random, sys
from dataclasses import dataclass

# ── audio must be pre-initialized before pygame.init ─────────────────────────
import pygame
pygame.mixer.pre_init(44100, -16, 2, 1024)
pygame.init()
pygame.mixer.init()

from pygame import Rect
from PIL import Image

# When frozen by PyInstaller the assets are bundled inside sys._MEIPASS;
# in development they live in the sibling piano/ directory.
if getattr(sys, "frozen", False):
    PIANO_ASSETS = os.path.join(sys._MEIPASS, "chords")
else:
    PIANO_ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "piano", "assets", "chords")
CHORD_ORDER  = ["major","minor","dominant7","major7","minor7","diminished","augmented"]
ROOTS        = ["C","Db","D","Eb","E","F","Gb","G","Ab","A","Bb","B"]

# ── Retro EGA-inspired palette ────────────────────────────────────────────────
BG       = (192, 192, 192)   # classic win-gray
LT       = (255, 255, 255)   # 3-D highlight
SH       = (128, 128, 128)   # 3-D shadow
DK       = ( 64,  64,  64)   # 3-D deep shadow
TEXT     = (  0,   0,   0)
PANEL_BG = (255, 255, 255)
DIM_TEXT = (100, 100, 100)
SEL_BG   = (  0,   0, 170)   # EGA dark blue  (selection)
SEL_FG   = (255, 255, 255)
OK_BG    = (  0, 170,   0)   # EGA dark green
OK_FG    = (255, 255, 255)
ERR_BG   = (170,   0,   0)   # EGA dark red
ERR_FG   = (255, 255, 255)
TITLE_FG = (255, 255, 255)

# Title-bar gradients per mode  (left_color, right_color)
TB = {
    "menu":      ((128,  0, 128), (255,  0, 255)),  # magenta
    "fingering": ((  0,  0, 170), ( 85, 85, 255)),  # blue
    "ear":       ((170,  0,   0), (255, 85,  85)),  # red
    "staff":     ((  0, 128,  0), ( 85, 255, 85)),  # green
    "quiz_notes":     ((  0, 128, 128), ( 85, 255, 255)),
    "quiz_intervals": ((128, 128,   0), (255, 255,  85)),
    "quiz_degree":    ((170,  85,   0), (255, 165,  85)),
    "quiz_keyboard":  ((128,   0, 128), (255,  85, 255)),
    "quiz_inversion": ((  0,  85, 170), ( 85, 170, 255)),
    "quiz_diatonic":  ((  0, 128,  64), ( 85, 255, 128)),
}

# Rainbow note-button colours (EGA bright)
NOTE_CLR = {
    "C" :(255,  85,  85), "Db":(255, 140,  85),
    "D" :(255, 210,  85), "Eb":(200, 255,  85),
    "E" :( 85, 255,  85), "F" :( 85, 255, 200),
    "Gb":( 85, 255, 255), "G" :( 85, 170, 255),
    "Ab":( 85,  85, 255), "A" :(170,  85, 255),
    "Bb":(255,  85, 255), "B" :(255,  85, 170),
}

# Mode / quiz accent colours (for labels, chord text, etc.)
MODE_CLR = {
    "fingering":      ( 0,   0, 170),
    "ear":            (170,  0,   0),
    "staff":          (  0, 128,   0),
    "quiz_notes":     (  0, 128, 128),
    "quiz_intervals": (128, 100,   0),
    "quiz_degree":    (170,  80,   0),
    "quiz_keyboard":  (128,   0, 128),
    "quiz_inversion": (  0,  85, 170),
    "quiz_diatonic":  (  0, 128,  64),
}

W, H = 700, 820

MODE_FINGERING = "fingering"
MODE_EAR       = "ear"
MODE_STAFF     = "staff"
QUIZ_NOTES     = "quiz_notes"
QUIZ_INTERVALS = "quiz_intervals"
QUIZ_DEGREE    = "quiz_degree"
QUIZ_KEYBOARD  = "quiz_keyboard"
QUIZ_INVERSION = "quiz_inversion"
QUIZ_DIATONIC  = "quiz_diatonic"
QUIZ_MODES  = [QUIZ_NOTES, QUIZ_INTERVALS, QUIZ_DEGREE,
               QUIZ_KEYBOARD, QUIZ_INVERSION, QUIZ_DIATONIC]
QUIZ_LABELS = ["Chord -> Notes","Intervals -> Type","Root -> Degree",
               "Keyboard -> Name","Inversion","Diatonic"]

# ── Theory data ───────────────────────────────────────────────────────────────
NOTE_SEMI   = {n:i for i,n in enumerate(ROOTS)}
SEMI_NOTE   = {v:k for k,v in NOTE_SEMI.items()}
SCALE_STEPS = [0,2,4,5,7,9,11]
DIAT_QUAL   = ["major","minor","minor","major","major","minor","diminished"]
ROMAN_NUMS  = ["I","ii","iii","IV","V","vi","vii*"]

def diatonic_chords(key):
    b=NOTE_SEMI[key]
    return [(SEMI_NOTE[(b+s)%12],q) for s,q in zip(SCALE_STEPS,DIAT_QUAL)]

# ── Helpers ───────────────────────────────────────────────────────────────────
def parse_info(name):
    d={}
    with open(os.path.join(PIANO_ASSETS,name,"info.txt")) as f:
        for line in f:
            if ":" in line:
                k,_,v=line.partition(":"); d[k.strip()]=v.strip()
    return d

def strip_oct(s):    return s.rstrip("0123456789")
def notes_clean(ns): return ", ".join(strip_oct(n) for n in ns.split(", "))
def pil2surf(img):   return pygame.image.fromstring(img.tobytes("raw","RGBA"),img.size,"RGBA")
def load_img(path,mw,mh):
    img=Image.open(path).convert("RGBA"); img.thumbnail((mw,mh),Image.LANCZOS)
    return pil2surf(img)
def short_chord(name):
    r,_,ct=name.partition("_")
    return r,ct.replace("dominant7","dom7").replace("major7","maj7").replace("minor7","min7")
def chord_display(name): r,s=short_chord(name); return f"{r} {s}"
def all_chords_list():
    return [f"{r}_{ct}" for r in ROOTS for ct in CHORD_ORDER
            if os.path.isdir(os.path.join(PIANO_ASSETS,f"{r}_{ct}"))]
def build_chord_list(root=None):
    if root:
        return [f"{root}_{ct}" for ct in CHORD_ORDER
                if os.path.isdir(os.path.join(PIANO_ASSETS,f"{root}_{ct}"))]
    lst=all_chords_list(); random.shuffle(lst); return lst
def shuffle_opts(correct,wrongs):
    opts=([correct]+list(wrongs))[:4]
    while len(opts)<4: opts.append("---")
    random.shuffle(opts); return opts,opts.index(correct)

# ── Win95 3-D drawing ─────────────────────────────────────────────────────────
def _borders_raised(s,r):
    pygame.draw.line(s,LT,r.topleft,(r.right-2,r.top))
    pygame.draw.line(s,LT,r.topleft,(r.left,r.bottom-2))
    pygame.draw.line(s,LT,(r.left+1,r.top+1),(r.right-3,r.top+1))
    pygame.draw.line(s,LT,(r.left+1,r.top+1),(r.left+1,r.bottom-3))
    pygame.draw.line(s,DK,(r.left,r.bottom-1),(r.right-1,r.bottom-1))
    pygame.draw.line(s,DK,(r.right-1,r.top),(r.right-1,r.bottom-1))
    pygame.draw.line(s,SH,(r.left+1,r.bottom-2),(r.right-2,r.bottom-2))
    pygame.draw.line(s,SH,(r.right-2,r.top+1),(r.right-2,r.bottom-2))

def _borders_sunken(s,r):
    pygame.draw.line(s,DK,r.topleft,(r.right-2,r.top))
    pygame.draw.line(s,DK,r.topleft,(r.left,r.bottom-2))
    pygame.draw.line(s,SH,(r.left+1,r.top+1),(r.right-3,r.top+1))
    pygame.draw.line(s,SH,(r.left+1,r.top+1),(r.left+1,r.bottom-3))
    pygame.draw.line(s,LT,(r.left,r.bottom-1),(r.right-1,r.bottom-1))
    pygame.draw.line(s,LT,(r.right-1,r.top),(r.right-1,r.bottom-1))

def raised(s,r,fill=None):
    s.fill(fill or BG,r); _borders_raised(s,r)

def sunken(s,r,fill=PANEL_BG):
    s.fill(fill,r); _borders_sunken(s,r)

def groupbox(s,r,label,font,label_clr=TEXT):
    lbl=font.render(f" {label} ",True,label_clr,BG); lw=lbl.get_width()
    y=r.top+font.get_height()//2
    pygame.draw.line(s,SH,(r.left,y),(r.left+8,y))
    pygame.draw.line(s,SH,(r.left+8+lw,y),(r.right-1,y))
    pygame.draw.line(s,LT,(r.left+1,y+1),(r.left+8,y+1))
    pygame.draw.line(s,LT,(r.left+8+lw,y+1),(r.right,y+1))
    pygame.draw.line(s,SH,(r.left,y),(r.left,r.bottom-1))
    pygame.draw.line(s,SH,(r.left,r.bottom-1),(r.right-1,r.bottom-1))
    pygame.draw.line(s,SH,(r.right-1,y),(r.right-1,r.bottom-1))
    pygame.draw.line(s,LT,(r.left+1,y+1),(r.left+1,r.bottom))
    pygame.draw.line(s,LT,(r.left+1,r.bottom),(r.right,r.bottom))
    pygame.draw.line(s,LT,(r.right,y+1),(r.right,r.bottom))
    s.blit(lbl,(r.left+9,r.top))

def titlebar(s,r,title,font,mode_key="menu"):
    tl,tr=TB.get(mode_key,TB["menu"])
    for i in range(r.height):
        t=i/max(r.height-1,1)
        color=(int(tl[0]+(tr[0]-tl[0])*t),int(tl[1]+(tr[1]-tl[1])*t),int(tl[2]+(tr[2]-tl[2])*t))
        pygame.draw.line(s,color,(r.left,r.top+i),(r.right,r.top+i))
    t=font.render(title,True,TITLE_FG)
    s.blit(t,(r.left+6,r.centery-t.get_height()//2))

def win_btn(s,r,text,font,hover=False,pressed_=False,bg=None,fg=TEXT):
    face=bg or BG
    s.fill(face,r)
    if pressed_:
        _borders_sunken(s,r)
        ox,oy=1,1
    else:
        _borders_raised(s,r)
        ox,oy=0,0
        if hover:
            inner=r.inflate(-4,-4)
            for x in range(inner.left,inner.right,2):
                s.set_at((x,inner.top),DK); s.set_at((x,inner.bottom-1),DK)
            for y in range(inner.top,inner.bottom,2):
                s.set_at((inner.left,y),DK); s.set_at((inner.right-1,y),DK)
    t=font.render(text,True,fg)
    s.blit(t,(r.centerx-t.get_width()//2+ox, r.centery-t.get_height()//2+oy))

def statusbar(s,r,text,font):
    s.fill(BG,r); pygame.draw.line(s,DK,r.topleft,(r.right,r.top))
    panel=Rect(r.left+4,r.top+3,r.width-8,r.height-6)
    sunken(s,panel,BG)
    t=font.render(text,True,TEXT)
    s.blit(t,(panel.left+4,panel.centery-t.get_height()//2))

def progress_bar(s,r,val,total,font):
    sunken(s,r)
    inner=r.inflate(-4,-4)
    filled=int(inner.width*val/max(total,1))
    if filled>0: s.fill(SEL_BG,Rect(inner.left,inner.top,filled,inner.height))
    t=font.render(f"{val}/{total}",True,TITLE_FG if filled>inner.width//2 else TEXT)
    s.blit(t,(r.centerx-t.get_width()//2,r.centery-t.get_height()//2))

TITLEBAR_H  = 22
STATUSBAR_H = 22

# ── Quiz generators ───────────────────────────────────────────────────────────
@dataclass
class QuizQ:
    question:    str
    options:     list
    correct:     int
    image:       object = None
    explanation: str   = ""   # one-line "answer = X"
    why:         str   = ""   # multi-line theory explanation (use \n to separate lines)

_ALL=None
def _all():
    global _ALL
    if _ALL is None: _ALL=all_chords_list()
    return _ALL

def gen_notes_q(chord,_):
    info=parse_info(chord); root,short=short_chord(chord)
    correct=notes_clean(info["Notes"]); nc=len(info["Notes"].split(", "))
    ivs=info.get("Intervals",""); _,_,ctype=chord.partition("_")
    same=[c for c in _all() if c.startswith(root+"_") and c!=chord]
    other=[c for c in _all() if not c.startswith(root+"_")]
    random.shuffle(same); random.shuffle(other)
    wrongs,seen=[],{correct}
    for c in same+other:
        inf=parse_info(c)
        if len(inf["Notes"].split(", "))==nc:
            w=notes_clean(inf["Notes"])
            if w not in seen: wrongs.append(w); seen.add(w)
        if len(wrongs)==3: break
    opts,ci=shuffle_opts(correct,wrongs)
    # build why
    iv_parts=ivs.split(", "); iv_disp="  .  ".join(iv_parts)
    type_why={
        "major":     ("Major: root + major 3rd (4 st) + perfect 5th (7 st). Bright, resolved sound.\n"
                      "The major 3rd is wide — it's what gives major chords their open, happy quality."),
        "minor":     ("Minor: root + minor 3rd (3 st) + perfect 5th (7 st). Darker, more pensive.\n"
                      "Lowering the 3rd by just one semitone from major shifts the emotional color significantly."),
        "diminished":("Diminished: root + minor 3rd (3 st) + diminished 5th (6 st). Very tense.\n"
                      "The tritone (6 st gap) is the most dissonant interval — it strongly wants to resolve."),
        "augmented": ("Augmented: root + major 3rd (4 st) + augmented 5th (8 st). Unstable, floating.\n"
                      "Raising the 5th creates symmetry (two equal 4 st gaps) and a dreamy tension."),
        "dominant7": ("Dom7: major triad + minor 7th (0-4-7-10). The tension chord of tonal music.\n"
                      "The major 3rd and minor 7th together form a tritone — the strongest pull toward I."),
        "major7":    ("Maj7: major triad + major 7th (0-4-7-11). Lush, dreamy, no strong pull.\n"
                      "The 7th is only one semitone below the octave, blending smoothly rather than clashing."),
        "minor7":    ("Min7: minor triad + minor 7th (0-3-7-10). Mellow and versatile.\n"
                      "Found everywhere in jazz and soul — as the ii chord in major, or i in minor keys."),
    }
    why_line=type_why.get(ctype,"")
    why=f"Intervals: {iv_disp}\n{why_line}"
    return QuizQ(f"Notes of  {root} {short}?",opts,ci,
                 explanation=f"{root} {short}:  {correct}",why=why)

def gen_intervals_q(chord,_):
    info=parse_info(chord); _,_,ctype=chord.partition("_")
    ivs=info.get("Intervals","0, 4, 7"); disp="  .  ".join(ivs.split(", "))
    sm={"major":"major","minor":"minor","diminished":"dim","augmented":"aug",
        "dominant7":"dom7","major7":"maj7","minor7":"min7"}
    correct=sm[ctype]; is7="7" in ctype
    pool=(["dom7","maj7","min7"]+[random.choice(["major","minor","aug"])]
          if is7 else ["major","minor","dim","aug"])
    wrongs=[o for o in pool if o!=correct]; random.shuffle(wrongs)
    opts,ci=shuffle_opts(correct,wrongs)
    iw={
        "major":     ("0-4-7: count up 4 semitones for the major 3rd, then 3 more for the perfect 5th.\n"
                      "The wide 3rd gives it a bright, resolved sound. Think: C → E → G."),
        "minor":     ("0-3-7: count up 3 semitones for the minor 3rd, then 4 more for the perfect 5th.\n"
                      "The narrow 3rd gives it a darker, more pensive sound. Think: C → Eb → G."),
        "diminished":("0-3-6: two stacked minor 3rds (3 + 3 semitones). Both 3rd and 5th are narrowed.\n"
                      "The diminished 5th (tritone) creates maximum tension — it wants to resolve outward."),
        "augmented": ("0-4-8: two stacked major 3rds (4 + 4 semitones). The 5th is raised one semitone.\n"
                      "The augmented 5th creates an unstable, floating quality — it pulls inward to resolve."),
        "dominant7": ("0-4-7-10: major triad + minor 7th (2 semitones below the octave).\n"
                      "The clash between the major 3rd and minor 7th creates tension that strongly resolves to I."),
        "major7":    ("0-4-7-11: major triad + major 7th (1 semitone below the octave).\n"
                      "The 7th is almost the octave, giving a lush, dreamy sound with no strong resolution urge."),
        "minor7":    ("0-3-7-10: minor triad + minor 7th. Soft and melancholic.\n"
                      "Common as the ii chord in major keys and the i chord in minor — very versatile in jazz."),
    }
    why=iw.get(ctype,"")
    return QuizQ(f"Chord type for intervals  {disp}?",opts,ci,
                 explanation=f"({ivs}) = {correct}",why=why)

def gen_degree_q(chord,_):
    info=parse_info(chord); root,short=short_chord(chord)
    notes=[strip_oct(n) for n in info["Notes"].split(", ")]
    choices=[("3rd",1),("5th",2)]
    if len(notes)>=4: choices.append(("7th",3))
    dl,di=random.choice(choices); correct=notes[di]
    wrongs=[n for n in ROOTS if n!=correct]; random.shuffle(wrongs)
    opts,ci=shuffle_opts(correct,wrongs[:3])
    degree_why={
        "3rd": ("The 3rd is 4 semitones above the root (major) or 3 semitones (minor).\n"
                "It's called the 3rd because it's the 3rd step of the scale: C D E — E is the 3rd of C.\n"
                "A major 3rd (4 st) gives brightness; a minor 3rd (3 st, one semitone lower) sounds darker.\n"
                "This single note shift is what makes C major vs C minor feel completely different."),
        "5th": ("The 5th is 7 semitones above the root — called 'perfect' because it's the same in major and minor.\n"
                "It reinforces the root and gives the chord its sense of weight and stability.\n"
                "Diminished chords lower it by one semitone (6 st), making the chord feel tense.\n"
                "Augmented chords raise it by one semitone (8 st), creating an unstable, floating quality."),
        "7th": ("The 7th adds color above the triad. It's the 7th step of the scale above the root.\n"
                "A major 7th (11 st) is just one semitone below the octave — lush, dreamy sound (maj7).\n"
                "A minor 7th (10 st) is two semitones below the octave — bluesy and tense (dom7, min7).\n"
                "Dom7 chords (major triad + minor 7th) create strong pull toward resolution."),
    }
    why=degree_why.get(dl,"")
    all_notes=", ".join(notes)
    return QuizQ(f"{dl} of  {root} {short}?",opts,ci,
                 explanation=f"{dl} of {root} {short} = {correct}  (all notes: {all_notes})",why=why)

def gen_keyboard_q(chord,_):
    root,_=short_chord(chord); correct=chord_display(chord)
    same=[chord_display(c) for c in _all() if c.startswith(root+"_") and c!=chord]
    other=[chord_display(c) for c in _all() if not c.startswith(root+"_")]
    random.shuffle(same); random.shuffle(other)
    opts,ci=shuffle_opts(correct,(same+other)[:3])
    kb=os.path.join(PIANO_ASSETS,chord,"keyboard.png")
    img=load_img(kb,520,110) if os.path.exists(kb) else None
    info=parse_info(chord); ns=notes_clean(info.get("Notes",""))
    why=f"Notes: {ns}\nLook for the pattern of gaps between highlighted keys — that's the interval structure."
    return QuizQ("Name this chord:",opts,ci,image=img,
                 explanation=f"Keys shown = {correct}",why=why)

def gen_inversion_q(chord,_):
    info=parse_info(chord); root,short=short_chord(chord)
    notes=[strip_oct(n) for n in info["Notes"].split(", ")]
    if len(notes)<3: return gen_degree_q(chord,_)
    ii=random.randint(0,2); names=["root position","1st inversion","2nd inversion"]; bass=notes[ii]
    chord_w=[n for n in notes[:3] if n!=bass]; extra=[n for n in ROOTS if n not in notes[:3]]
    random.shuffle(extra); opts,ci=shuffle_opts(bass,chord_w+extra[:1])
    inv_why={
        "root position": ("Root position: the root is the lowest note. The most grounded, stable voicing.\n"
                          "You hear the chord's 'home' note at the bottom, which reinforces its identity."),
        "1st inversion": ("1st inversion: the 3rd is in the bass (root moved to the top).\n"
                          "Slightly lighter and less final than root position — good for smooth bass movement.\n"
                          "Example: C major 1st inversion has E in the bass: E-G-C."),
        "2nd inversion": ("2nd inversion: the 5th is in the bass (root and 3rd both moved up).\n"
                          "Feels unstable and 'in motion' — often used as a passing or cadential chord.\n"
                          "Example: C major 2nd inversion has G in the bass: G-C-E."),
    }
    why=inv_why.get(names[ii],"")
    all_notes=", ".join(notes[:3])
    return QuizQ(f"{root} {short}  [{names[ii]}]\nBass note?",opts,ci,
                 explanation=f"{names[ii]} bass = {bass}  (chord tones: {all_notes})",why=why)

def gen_diatonic_q(chord,_):
    key=random.choice(ROOTS); diat=diatonic_chords(key)
    dset={(r,q) for r,q in diat}; sq={"major":"major","minor":"minor","diminished":"dim"}
    scale_notes=[SEMI_NOTE[(NOTE_SEMI[key]+s)%12] for s in SCALE_STEPS]
    scale_str="  ".join(f"{n}({ROMAN_NUMS[i]})" for i,n in enumerate(scale_notes))
    if random.random()<0.5:
        cr,cq=random.choice(diat); correct=f"{cr} {sq[cq]}"
        non=[f"{r} {sq[q]}" for r in ROOTS for q in sq if (r,q) not in dset]
        random.shuffle(non); opts,ci=shuffle_opts(correct,non[:3])
        idx=next(i for i,(r,q) in enumerate(diat) if r==cr and q==cq)
        why=(f"{key} major scale: {scale_str}\n"
             f"Each scale degree builds a chord: I=maj, ii=min, iii=min, IV=maj, V=maj, vi=min, vii*=dim.")
        return QuizQ(f"Diatonic to  {key} major?",opts,ci,
                     explanation=f"{correct} = {ROMAN_NUMS[idx]} in {key}",why=why)
    else:
        ri=random.randint(0,6); cr,cq=diat[ri]; correct=f"{cr} {sq[cq]}"
        others=[f"{r} {sq[q]}" for i,(r,q) in enumerate(diat) if i!=ri]
        random.shuffle(others); opts,ci=shuffle_opts(correct,others[:3])
        why=(f"{key} major scale: {scale_str}\n"
             f"Each scale degree builds a chord: I=maj, ii=min, iii=min, IV=maj, V=maj, vi=min, vii*=dim.")
        return QuizQ(f"{ROMAN_NUMS[ri]} chord in  {key} major?",opts,ci,
                     explanation=f"{ROMAN_NUMS[ri]} in {key} = {correct}",why=why)

QUIZ_GEN={QUIZ_NOTES:gen_notes_q,QUIZ_INTERVALS:gen_intervals_q,QUIZ_DEGREE:gen_degree_q,
          QUIZ_KEYBOARD:gen_keyboard_q,QUIZ_INVERSION:gen_inversion_q,QUIZ_DIATONIC:gen_diatonic_q}

# ── App ───────────────────────────────────────────────────────────────────────
class App:
    MENU="menu"; TEST="test"; QUIZ="quiz"

    def __init__(self):
        pygame.display.set_caption("Chord Reading Test")
        self.fullscreen=False
        self.screen=pygame.display.set_mode((W,H))
        self.clock=pygame.time.Clock()

        def mf(sz,bold=False): return pygame.font.SysFont("couriernew",sz,bold=bold)
        self.f_title=mf(13,True); self.f_big=mf(24,True); self.f_mid=mf(15)
        self.f_small=mf(12);      self.f_hint=mf(11);     self.f_btn=mf(12,True)
        self.f_prog=mf(11,True);  self.f_finger=mf(16,True); self.f_huge=mf(52,True)
        self.f_qbig=mf(14,True);  self.f_qans=mf(13);     self.f_nb=mf(13,True)

        self.state="menu"; self.active_mode="menu"
        self._build_menu_buttons(); self.note_mode_overlay=None

        self.test_mode=MODE_FINGERING; self.chord_list=[]; self.chord_idx=0
        self.revealed=False; self.show_notes=False; self.audio_path=None
        self.staff_surf=self.lh_surf=self.rh_surf=self.kb_surf=None
        self.mode_label=""; self.btn_notes=Rect(0,0,1,1)

        self.quiz_mode=QUIZ_NOTES; self.quiz_list=[]; self.quiz_idx=0
        self.current_q=None; self.answered=False; self.selected=None
        self.ans_rects=[Rect(0,0,1,1)]*4

        self.btn_back=Rect(6,  TITLEBAR_H+4,90,26)
        self.btn_prev=Rect(W-196,TITLEBAR_H+4,90,26)
        self.btn_next=Rect(W-100,TITLEBAR_H+4,90,26)
        self.CT=TITLEBAR_H+36   # content top
        self.CB=H-STATUSBAR_H-4 # content bottom

    # ── Menu ──────────────────────────────────────────────────────────────────
    def _build_menu_buttons(self):
        bw,bh,gap=78,36,6; tw=6*bw+5*gap; sx=(W-tw)//2
        self.note_buttons={}
        for i,root in enumerate(ROOTS):
            col,row=i%6,i//6
            self.note_buttons[root]=Rect(sx+col*(bw+gap),120+row*(bh+gap),bw,bh)
        bw2,bh2,g2=178,32,8; tw2=3*bw2+2*g2; sx2=(W-tw2)//2
        self.btn_rand={
            MODE_FINGERING:Rect(sx2,         238,bw2,bh2),
            MODE_EAR:      Rect(sx2+bw2+g2,  238,bw2,bh2),
            MODE_STAFF:    Rect(sx2+2*(bw2+g2),238,bw2,bh2),
        }
        bw3,bh3,g3=204,32,6; tw3=3*bw3+2*g3; sx3=(W-tw3)//2
        self.btn_quiz={}
        for i,mode in enumerate(QUIZ_MODES):
            col,row=i%3,i//3
            self.btn_quiz[mode]=Rect(sx3+col*(bw3+g3),328+row*(bh3+g3),bw3,bh3)

    def _draw_menu(self):
        s=self.screen; s.fill(BG); mx,my=pygame.mouse.get_pos()
        titlebar(s,Rect(0,0,W,TITLEBAR_H),"  Chord Reading Test",self.f_title,"menu")

        # By Note
        groupbox(s,Rect(10,100,W-20,110),"Drill by Note",self.f_hint,
                 label_clr=TB["fingering"][0])
        for root,rect in self.note_buttons.items():
            clr=NOTE_CLR[root]; hover=rect.collidepoint(mx,my)
            win_btn(s,rect,root,self.f_nb,hover=hover,bg=clr,fg=TEXT)

        # Random Practice
        groupbox(s,Rect(10,228,W-20,58),"Random Practice",self.f_hint,
                 label_clr=TB["ear"][0])
        lbls={MODE_FINGERING:"Fingering",MODE_EAR:"Ear Training",MODE_STAFF:"Staff Reading"}
        clrs={MODE_FINGERING:TB["fingering"][0],MODE_EAR:TB["ear"][0],MODE_STAFF:TB["staff"][0]}
        for mode,rect in self.btn_rand.items():
            win_btn(s,rect,lbls[mode],self.f_btn,hover=rect.collidepoint(mx,my),
                    bg=clrs[mode],fg=TITLE_FG)

        # Theory Quizzes
        groupbox(s,Rect(10,296,W-20,110),"Theory Quizzes",self.f_hint,
                 label_clr=TB["quiz_keyboard"][0])
        for i,(mode,rect) in enumerate(self.btn_quiz.items()):
            clr=list(MODE_CLR.values())[i+3]
            win_btn(s,rect,QUIZ_LABELS[i],self.f_btn,hover=rect.collidepoint(mx,my),
                    bg=clr,fg=TITLE_FG)

        if self.note_mode_overlay: self._draw_note_overlay(s,mx,my)

        statusbar(s,Rect(0,H-STATUSBAR_H,W,STATUSBAR_H),
                  "F=Fullscreen   Q=Quit   Click a note or button to begin",self.f_hint)
        pygame.display.flip()

    def _draw_note_overlay(self,s,mx,my):
        root,rf,re,rs=self.note_mode_overlay
        ov=pygame.Surface((W,H),pygame.SRCALPHA); ov.fill((0,0,0,140)); s.blit(ov,(0,0))
        card=Rect(W//2-170,H//2-80,340,160); raised(s,card)
        tb=Rect(card.left+2,card.top+2,card.width-4,TITLEBAR_H)
        titlebar(s,tb,f"  {root}  --  Select mode",self.f_title,"menu")
        for rect,label,mode in [(rf,"Fingering","fingering"),
                                 (re,"Ear Training","ear"),
                                 (rs,"Staff Reading","staff")]:
            win_btn(s,rect,label,self.f_btn,hover=rect.collidepoint(mx,my),
                    bg=TB[mode][0],fg=TITLE_FG)
        ch=self.f_hint.render("Esc or click outside to cancel",True,DIM_TEXT)
        s.blit(ch,(card.centerx-ch.get_width()//2,card.bottom-18))

    def _open_note_overlay(self,root):
        bw,bh,gap=90,30,8; total=3*bw+2*gap; sx=W//2-total//2; y=H//2+10
        self.note_mode_overlay=(root,Rect(sx,y,bw,bh),Rect(sx+bw+gap,y,bw,bh),
                                 Rect(sx+2*(bw+gap),y,bw,bh))

    def _menu_click(self,pos):
        if self.note_mode_overlay:
            root,rf,re,rs=self.note_mode_overlay
            if rf.collidepoint(pos): self.note_mode_overlay=None; self._start_test(MODE_FINGERING,root); return
            if re.collidepoint(pos): self.note_mode_overlay=None; self._start_test(MODE_EAR,root);       return
            if rs.collidepoint(pos): self.note_mode_overlay=None; self._start_test(MODE_STAFF,root);     return
            self.note_mode_overlay=None; return
        for root,rect in self.note_buttons.items():
            if rect.collidepoint(pos): self._open_note_overlay(root); return
        for mode,rect in self.btn_rand.items():
            if rect.collidepoint(pos): self._start_test(mode,None); return
        for mode,rect in self.btn_quiz.items():
            if rect.collidepoint(pos): self._start_quiz(mode); return

    # ── Practice ──────────────────────────────────────────────────────────────
    def _start_test(self,mode,root):
        self.test_mode=mode; self.chord_list=build_chord_list(root); self.chord_idx=0
        labels={MODE_FINGERING:"Fingering",MODE_EAR:"Ear Training",MODE_STAFF:"Staff Reading"}
        self.mode_label=f"{labels[mode]}  [{root or 'Random'}]"
        self.active_mode=mode; self.state=self.TEST; self._load_chord()

    def _load_chord(self):
        self.revealed=self.show_notes=False
        self.staff_surf=self.lh_surf=self.rh_surf=self.kb_surf=None
        chord=self.chord_list[self.chord_idx]; d=os.path.join(PIANO_ASSETS,chord)
        self.audio_path=os.path.join(d,"audio.mp3")
        if self.test_mode==MODE_EAR and os.path.exists(self.audio_path):
            pygame.mixer.music.load(self.audio_path); pygame.mixer.music.play()
        if self.test_mode==MODE_STAFF:
            sp=os.path.join(d,"staff.png")
            if os.path.exists(sp): self.staff_surf=load_img(sp,280,140)

    def _reveal(self):
        if self.revealed: return
        self.revealed=True
        d=os.path.join(PIANO_ASSETS,self.chord_list[self.chord_idx])
        for attr,fn,sz in [("lh_surf","fingering_lh.png",(185,138)),
                            ("rh_surf","fingering_rh.png",(185,138)),
                            ("kb_surf","keyboard.png",(500,110))]:
            p=os.path.join(d,fn)
            if os.path.exists(p): setattr(self,attr,load_img(p,*sz))
        if self.test_mode!=MODE_EAR and os.path.exists(self.audio_path):
            pygame.mixer.music.load(self.audio_path); pygame.mixer.music.play()

    def _repeat_audio(self):
        if self.audio_path and os.path.exists(self.audio_path):
            pygame.mixer.music.load(self.audio_path); pygame.mixer.music.play()

    def _next_chord(self): self.chord_idx=(self.chord_idx+1)%len(self.chord_list); self._load_chord()
    def _prev_chord(self): self.chord_idx=(self.chord_idx-1)%len(self.chord_list); self._load_chord()

    def _draw_test(self):
        s=self.screen; s.fill(BG); mx,my=pygame.mouse.get_pos()
        chord=self.chord_list[self.chord_idx]; info=parse_info(chord)
        root,short=short_chord(chord); cx=W//2; acc=MODE_CLR[self.test_mode]

        self._draw_chrome(s,mx,my)
        y=self.CT+6

        if self.test_mode==MODE_FINGERING:
            cs=self.f_big.render(f"{root}  {short}",True,acc)
            y+=self._cblit(s,cs,cx,y)+6; y=self._notes_toggle(s,info,cx,y)
        elif self.test_mode==MODE_EAR:
            if not self.revealed:
                qs=self.f_huge.render("?",True,acc)
                y+=self._cblit(s,qs,cx,y)+4
                rh=self.f_hint.render("[R] replay audio",True,DIM_TEXT)
                self._cblit(s,rh,cx,y); y+=rh.get_height()+4
            else:
                cs=self.f_big.render(f"{root}  {short}",True,acc)
                y+=self._cblit(s,cs,cx,y)+6; y=self._notes_toggle(s,info,cx,y)
        elif self.test_mode==MODE_STAFF:
            if self.staff_surf:
                iw,ih=self.staff_surf.get_size()
                card=Rect(cx-iw//2-10,y,iw+20,ih+14)
                sunken(s,card); s.blit(self.staff_surf,(cx-iw//2,y+7)); y+=ih+22
            if self.revealed:
                cs=self.f_big.render(f"{root}  {short}",True,acc)
                y+=self._cblit(s,cs,cx,y)+6; y=self._notes_toggle(s,info,cx,y)

        if not self.revealed:
            hint_map={MODE_FINGERING:"[SPACE] Reveal fingerings & play",
                      MODE_EAR:"[SPACE] Reveal name & fingerings",
                      MODE_STAFF:"[SPACE] Reveal name & fingerings"}
            h=self.f_hint.render(hint_map[self.test_mode],True,DIM_TEXT); self._cblit(s,h,cx,y)
        else:
            y+=8; self._draw_fingerings(s,info,cx,y)

        self._draw_statusbar(s,self.chord_idx,len(self.chord_list))
        pygame.display.flip()

    def _notes_toggle(self,s,info,cx,y):
        if self.show_notes:
            ns=self.f_mid.render(info.get("Notes",""),True,TEXT)
            y+=self._cblit(s,ns,cx,y)+2; label="[T] Hide notes"
        else:
            label="[T] Show notes"
        tog=self.f_hint.render(label,True,DIM_TEXT)
        self.btn_notes=Rect(cx-tog.get_width()//2-4,y,tog.get_width()+8,tog.get_height()+2)
        self._cblit(s,tog,cx,y); return y+tog.get_height()+6

    def _draw_fingerings(self,s,info,cx,y):
        cw,ch=218,194; lhx,rhx=cx-cw-8,cx+8
        lh_clr=TB["ear"][0]; rh_clr=TB["staff"][0]
        for cx2,surf,label,fkey,clr in [
            (lhx,self.lh_surf,"Left Hand","LH Fingering",lh_clr),
            (rhx,self.rh_surf,"Right Hand","RH Fingering",rh_clr)]:
            sunken(s,Rect(cx2,y,cw,ch))
            lbl=self.f_small.render(label,True,clr)
            s.blit(lbl,(cx2+cw//2-lbl.get_width()//2,y+5))
            if surf:
                iw,ih=surf.get_size(); s.blit(surf,(cx2+cw//2-iw//2,y+22))
            fg=self.f_finger.render(info.get(fkey,""),True,clr)
            s.blit(fg,(cx2+cw//2-fg.get_width()//2,y+ch-22))
        y+=ch+8
        if self.kb_surf:
            iw,ih=self.kb_surf.get_size()
            card=Rect(cx-iw//2-10,y,iw+20,ih+12)
            sunken(s,card); s.blit(self.kb_surf,(cx-iw//2,y+6))

    # ── Quiz ──────────────────────────────────────────────────────────────────
    def _start_quiz(self,mode):
        self.quiz_mode=mode; self.quiz_list=build_chord_list(None); self.quiz_idx=0
        self.mode_label=f"{QUIZ_LABELS[QUIZ_MODES.index(mode)]}  [All Chords]"
        self.active_mode=mode; self.state=self.QUIZ; self._load_question()

    def _load_question(self):
        self.answered=False; self.selected=None
        self.current_q=QUIZ_GEN[self.quiz_mode](self.quiz_list[self.quiz_idx],self.quiz_list)

    def _answer(self,idx):
        if self.answered: return
        self.answered=True; self.selected=idx

    def _next_question(self):
        if not self.answered: return
        self.quiz_idx=(self.quiz_idx+1)%len(self.quiz_list); self._load_question()

    def _draw_quiz(self):
        s=self.screen; s.fill(BG); mx,my=pygame.mouse.get_pos()
        q=self.current_q; cx=W//2; acc=MODE_CLR[self.quiz_mode]

        self._draw_chrome(s,mx,my)
        y=self.CT+8

        for line in q.question.split("\n"):
            qs=self.f_qbig.render(line,True,TEXT); y+=self._cblit(s,qs,cx,y)+3
        y+=6

        if q.image:
            iw,ih=q.image.get_size()
            card=Rect(cx-iw//2-10,y,iw+20,ih+12)
            sunken(s,card); s.blit(q.image,(cx-iw//2,y+6)); y+=ih+20
        y+=4

        # 2×2 answer buttons
        bw,bh,gx,gy=308,46,10,8
        positions=[(cx-bw-gx//2,y),(cx+gx//2,y),(cx-bw-gx//2,y+bh+gy),(cx+gx//2,y+bh+gy)]
        keys=["1","2","3","4"]
        self.ans_rects=[]
        for i,(bx,by) in enumerate(positions):
            rect=Rect(bx,by,bw,bh); self.ans_rects.append(rect)
            label=f" {keys[i]}.  {q.options[i]}"
            if not self.answered:
                win_btn(s,rect,label,self.f_qans,hover=rect.collidepoint(mx,my))
            elif i==q.correct:
                s.fill(OK_BG,rect); _borders_raised(s,rect)
                t=self.f_qans.render(label,True,OK_FG); s.blit(t,(rect.left+8,rect.centery-t.get_height()//2))
            elif i==self.selected:
                s.fill(ERR_BG,rect); _borders_raised(s,rect)
                t=self.f_qans.render(label,True,ERR_FG); s.blit(t,(rect.left+8,rect.centery-t.get_height()//2))
            else:
                win_btn(s,rect,label,self.f_qans,fg=DIM_TEXT)

        y+=bh*2+gy+12
        if self.answered:
            fb_clr=OK_BG if self.selected==q.correct else ERR_BG
            fb_txt="CORRECT !" if self.selected==q.correct else "INCORRECT"
            fb=self.f_mid.render(fb_txt,True,fb_clr); y+=self._cblit(s,fb,cx,y)+3
            if q.explanation:
                ex=self.f_hint.render(q.explanation,True,DIM_TEXT); self._cblit(s,ex,cx,y); y+=ex.get_height()+4
            if q.why:
                for line in q.why.split("\n"):
                    if line.strip():
                        wl=self.f_hint.render(line,True,DIM_TEXT); self._cblit(s,wl,cx,y); y+=wl.get_height()+2
                y+=4
            nxt=self.f_hint.render("[SPACE] or [->] for next",True,DIM_TEXT); self._cblit(s,nxt,cx,y)

        self._draw_statusbar(s,self.quiz_idx,len(self.quiz_list))
        pygame.display.flip()

    # ── Shared ────────────────────────────────────────────────────────────────
    def _cblit(self,s,img,cx,y):
        s.blit(img,(cx-img.get_width()//2,y)); return img.get_height()

    def _draw_chrome(self,s,mx,my):
        titlebar(s,Rect(0,0,W,TITLEBAR_H),f"  {self.mode_label}",self.f_title,self.active_mode)
        win_btn(s,self.btn_back,"< Menu",self.f_btn,hover=self.btn_back.collidepoint(mx,my))
        win_btn(s,self.btn_prev,"< Prev",self.f_btn,hover=self.btn_prev.collidepoint(mx,my))
        acc_clr=MODE_CLR.get(self.active_mode,SEL_BG)
        win_btn(s,self.btn_next,"Next >",self.f_btn,hover=self.btn_next.collidepoint(mx,my),
                bg=acc_clr,fg=TITLE_FG)
        y2=TITLEBAR_H+32
        pygame.draw.line(s,SH,(0,y2),(W,y2)); pygame.draw.line(s,LT,(0,y2+1),(W,y2+1))

    def _draw_statusbar(self,s,idx,total):
        statusbar(s,Rect(0,H-STATUSBAR_H,W,STATUSBAR_H),
                  "  [R] Audio   [T] Notes   [D/M] Menu   [F] Fullscreen",self.f_hint)
        progress_bar(s,Rect(W-162,H-STATUSBAR_H+3,152,STATUSBAR_H-6),idx+1,total,self.f_prog)

    # ── Main loop ─────────────────────────────────────────────────────────────
    def run(self):
        while True:
            self.clock.tick(60)
            for event in pygame.event.get():
                if event.type==pygame.QUIT: pygame.quit(); sys.exit()
                if event.type==pygame.KEYDOWN:
                    k=event.key
                    if k==pygame.K_q: pygame.quit(); sys.exit()
                    if k==pygame.K_f:
                        self.fullscreen=not self.fullscreen
                        flags=pygame.FULLSCREEN if self.fullscreen else 0
                        self.screen=pygame.display.set_mode((W,H) if not self.fullscreen else (0,0),flags)
                    if k==pygame.K_ESCAPE or k==pygame.K_d:
                        if self.note_mode_overlay: self.note_mode_overlay=None
                        elif self.state in (self.TEST,self.QUIZ): self.state=self.MENU; self.active_mode="menu"
                        elif k==pygame.K_ESCAPE: pygame.quit(); sys.exit()
                    if self.state==self.TEST:
                        if k==pygame.K_SPACE:
                            if not self.revealed: self._reveal()
                            else: self._next_chord()
                        if k==pygame.K_RIGHT: self._next_chord()
                        if k==pygame.K_LEFT:  self._prev_chord()
                        if k==pygame.K_r:     self._repeat_audio()
                        if k==pygame.K_t:     self.show_notes=not self.show_notes
                        if k==pygame.K_m:     self.state=self.MENU; self.active_mode="menu"
                    elif self.state==self.QUIZ:
                        if k in (pygame.K_1,pygame.K_KP1): self._answer(0)
                        if k in (pygame.K_2,pygame.K_KP2): self._answer(1)
                        if k in (pygame.K_3,pygame.K_KP3): self._answer(2)
                        if k in (pygame.K_4,pygame.K_KP4): self._answer(3)
                        if k in (pygame.K_SPACE,pygame.K_RIGHT): self._next_question()
                        if k==pygame.K_LEFT and not self.answered:
                            self.quiz_idx=(self.quiz_idx-1)%len(self.quiz_list); self._load_question()
                        if k==pygame.K_m: self.state=self.MENU; self.active_mode="menu"
                if event.type==pygame.MOUSEBUTTONDOWN:
                    pos=event.pos
                    if self.state==self.MENU: self._menu_click(pos)
                    elif self.state==self.TEST:
                        if self.btn_back.collidepoint(pos): self.state=self.MENU; self.active_mode="menu"
                        elif self.btn_next.collidepoint(pos): self._next_chord()
                        elif self.btn_prev.collidepoint(pos): self._prev_chord()
                        elif self.btn_notes.collidepoint(pos): self.show_notes=not self.show_notes
                    elif self.state==self.QUIZ:
                        if self.btn_back.collidepoint(pos): self.state=self.MENU; self.active_mode="menu"
                        elif self.btn_next.collidepoint(pos): self._next_question()
                        elif self.btn_prev.collidepoint(pos):
                            if not self.answered:
                                self.quiz_idx=(self.quiz_idx-1)%len(self.quiz_list); self._load_question()
                        else:
                            for i,r in enumerate(self.ans_rects):
                                if r.collidepoint(pos): self._answer(i); break

            if self.state==self.MENU:   self._draw_menu()
            elif self.state==self.TEST: self._draw_test()
            else:                       self._draw_quiz()

if __name__=="__main__":
    App().run()
