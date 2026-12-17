# Paper-cut layer for v3: every item sits behind the speaker (person mask laid back on top).
# x, y = centre as fraction of the frame; times in seconds of the cut.
MEMES = [  # (file, start, end, x, y, rot, enter-from)
 ("memes/m1_kaasu_kudu.png",     3.95,  6.05, 0.50, 0.215, -3, "left"),
 ("memes/m3_vadivelu_happy.png", 10.15, 12.10, 0.50, 0.215,  3, "right"),
 ("memes/m5_vadivelu_aiyo.png",  64.20, 65.95, 0.50, 0.215, -3, "left"),
 ("memes/m4_twist.png",          93.60, 95.70, 0.50, 0.215,  3, "right"),
 ("memes/m6_anna_mass.png",     100.90,102.60, 0.50, 0.215, -2, "left"),
]
# NotebookLM scene (PDF -> NotebookLM -> Tamil video, with chat bubbles); puriyala meme inside it
SCENE = [
 dict(asset="backdrop", start=37.80, end=53.00, x=0.50, y=0.235, rot=-1.2, enter="top", sfx="paper_whoosh"),
 dict(asset="pdf",      start=38.85, end=53.00, x=0.27, y=0.205, rot=-7, enter="left", sfx="paper_slap",
      path=dict(t0=43.95, t1=44.55, x=0.655, y=0.175, rot=-14, scale=0.55)),
 dict(asset="bubble1",  start=40.45, end=41.45, x=0.70, y=0.150, rot=3, enter="pop", sfx="pop"),
 dict(asset="meme:memes/m2_puriyala.png", start=41.45, end=43.40, x=0.70, y=0.235, rot=4, enter="right", sfx="paper_slap", w=0.50),
 dict(asset="nblm",     start=43.40, end=53.00, x=0.72, y=0.225, rot=3, enter="right", sfx="paper_slap"),
 dict(asset="paperclip",start=44.55, end=53.00, x=0.64, y=0.130, rot=-12, enter="pop", sfx="pen_tick", scale=1.3),
 dict(asset="arrow",    start=45.20, end=53.00, x=0.50, y=0.22, rot=0, enter="draw", sfx="marker",
      pts=[(0.60,0.30),(0.52,0.36),(0.42,0.34),(0.36,0.29)]),
 dict(asset="player",   start=45.95, end=53.00, x=0.27, y=0.215, rot=-4, enter="left", sfx="paper_slap"),
 dict(asset="tag_tamil",start=46.55, end=53.00, x=0.17, y=0.135, rot=-10, enter="slam", sfx="stamp"),
 dict(asset="bubble2",  start=48.40, end=53.00, x=0.70, y=0.105, rot=-3, enter="pop", sfx="pop"),
 dict(asset="stamp_test",start=51.55, end=53.00, x=0.50, y=0.320, rot=-8, enter="slam", sfx="stamp", scale=1.35),
]
TOUCHES = [
 dict(asset="label_top5", start=12.00, end=14.60, x=0.82, y=0.33, rot=6,  enter="right", sfx="paper_slap"),
 dict(asset="star",       start=12.15, end=14.60, x=0.18, y=0.30, rot=-12, enter="pop", sfx="pop_soft"),
 dict(asset="note_az",    start=27.40, end=29.85, x=0.82, y=0.31, rot=5,  enter="right", sfx="paper_slap"),
 dict(asset="stamp_free", start=60.30, end=62.60, x=0.78, y=0.30, rot=-9, enter="slam", sfx="stamp", scale=1.3),
 dict(asset="label_agents",start=77.95,end=80.10, x=0.20, y=0.31, rot=-5, enter="left", sfx="paper_slap"),
 dict(asset="burst_new",  start=83.70, end=86.20, x=0.80, y=0.30, rot=8,  enter="pop", sfx="pop_bright"),
 dict(asset="stamp_oss",  start=99.00, end=100.80, x=0.24, y=0.33, rot=-7, enter="slam", sfx="stamp", scale=1.15),
 dict(asset="star",       start=99.15, end=100.80, x=0.80, y=0.30, rot=14, enter="pop", sfx="pop_soft"),
]
def items():
    out=[]
    for f,s,e,x,y,r,d in MEMES:
        out.append(dict(asset="meme:"+f,start=s,end=e,x=x,y=y,rot=r,enter=d,sfx="paper_whoosh",w=0.80))
    return out+SCENE+TOUCHES
