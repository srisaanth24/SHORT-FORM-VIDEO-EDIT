"""Person masks in SOURCE coordinates every 4th frame inside the windows where paper items are
on screen, for plugins/papercut.py (plan "paper_masks"). Stored as uint8 320x320 maps; the
plugin warps them with the same camera transform as the footage.

  python3 precompute_masks.py tight60.mp4 windows.json masks_src.npz
windows.json: [[start_s, end_s], ...] (the paper items' times, merged, +0.1 s each side)."""
import json, subprocess, numpy as np, cv2, onnxruntime as ort, time, sys, os
src, winf, out = sys.argv[1], sys.argv[2], sys.argv[3]
win = json.load(open(winf))
pr = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
     'stream=width,height,r_frame_rate:stream_side_data=rotation', '-of', 'json', src]))['streams'][0]
W, H = pr['width'], pr['height']
if any(abs(d.get('rotation', 0)) == 90 for d in pr.get('side_data_list', [])): W, H = H, W
a, b = pr['r_frame_rate'].split('/'); fps = float(a) / float(b)
so = ort.SessionOptions(); so.intra_op_num_threads = 2
s = ort.InferenceSession(os.path.expanduser('~/.cache/professionalshotss/u2net_human_seg.onnx'), so, providers=['CPUExecutionProvider'])
inp = s.get_inputs()[0].name
mean = np.array([0.485, 0.456, 0.406], np.float32); std = np.array([0.229, 0.224, 0.225], np.float32)
def need(n):
    t = n / fps
    return n % 4 == 0 and any(a <= t <= b for a, b in win)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
masks = {}; n = 0; t0 = time.time()
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    if need(n):
        f = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        x = cv2.resize(f, (320, 320), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32) / 255
        x = ((x - mean) / std).transpose(2, 0, 1)[None]
        o = s.run(None, {inp: x})[0][0, 0]
        o = (o - o.min()) / (o.max() - o.min() + 1e-6)
        masks[n] = (np.clip((o - 0.35) / 0.4, 0, 1) * 255).astype(np.uint8)
        if len(masks) % 50 == 0: print(len(masks), round(time.time() - t0), flush=True)
    n += 1
np.savez_compressed(out, idx=np.array(sorted(masks)), m=np.stack([masks[k] for k in sorted(masks)]))
print('done', len(masks), round(time.time() - t0))
