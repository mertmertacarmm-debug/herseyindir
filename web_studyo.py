import os, uuid, threading, time, subprocess, urllib.request
from flask import Flask, send_file, request, jsonify
import yt_dlp, qrcode
from PIL import Image

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = None
UPLOAD_FOLDER = "islenen_dosyalar"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def temizle():
    while True:
        time.sleep(300)
        for f in os.listdir(UPLOAD_FOLDER):
            p = os.path.join(UPLOAD_FOLDER, f)
            if os.path.isfile(p) and time.time() - os.path.getmtime(p) > 900:
                try: os.remove(p)
                except: pass

threading.Thread(target=temizle, daemon=True).start()

@app.route('/manifest.json')
def manifest(): return send_file("manifest.json")

@app.route('/icon.png')
def icon(): return send_file("icon.png")

@app.route('/HerSeyIndir.apk')
def apk_indir():
    return send_file("HerSeyIndir.apk", as_attachment=True)

@app.route('/')
def ana_sayfa(): return send_file("index.html")

@app.route('/dosya/<dosya_adi>')
def dosya_indir(dosya_adi): return send_file(os.path.join(UPLOAD_FOLDER, dosya_adi), as_attachment=True)

@app.route('/api/indir', methods=['POST'])
def api_indir():
    v = request.json; url = v.get('url'); fmt = v.get('format'); uid = str(uuid.uuid4())[:8]
    try:
        if fmt == 'mp3':
            ayar = {'format': 'bestaudio/best', 'outtmpl': os.path.join(UPLOAD_FOLDER, f"{uid}.%(ext)s"), 'noplaylist': True, 'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'}]}
            with yt_dlp.YoutubeDL(ayar) as ydl: ydl.download([url])
            return jsonify({"basarili": True, "dosya": f"{uid}.mp3"})
        elif fmt == 'sessiz':
            ham = os.path.join(UPLOAD_FOLDER, f"ham_{uid}.mp4")
            ayar = {'format': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080]/best', 'outtmpl': ham, 'noplaylist': True}
            with yt_dlp.YoutubeDL(ayar) as ydl: ydl.download([url])
            cikti = f"sessiz_{uid}.mp4"
            subprocess.run(['ffmpeg', '-y', '-i', ham, '-c:v', 'copy', '-an', os.path.join(UPLOAD_FOLDER, cikti)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return jsonify({"basarili": True, "dosya": cikti})
        else:
            cikti = f"{uid}.mp4"
            ayar = {'format': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080]/best', 'outtmpl': os.path.join(UPLOAD_FOLDER, cikti), 'noplaylist': True}
            with yt_dlp.YoutubeDL(ayar) as ydl: ydl.download([url])
            return jsonify({"basarili": True, "dosya": cikti})
    except Exception as e: return jsonify({"basarili": False, "hata": str(e)[:80]})

@app.route('/api/klip', methods=['POST'])
def api_klip():
    g = request.files['gorsel']; s = request.files['ses']; uid = str(uuid.uuid4())[:8]
    gy = os.path.join(UPLOAD_FOLDER, f"g_{uid}_{g.filename}"); sy = os.path.join(UPLOAD_FOLDER, f"s_{uid}_{s.filename}")
    ad = f"klip_{uid}.mp4"; cy = os.path.join(UPLOAD_FOLDER, ad); g.save(gy); s.save(sy)
    try:
        if os.path.splitext(gy)[1].lower() in ['.jpg', '.jpeg', '.png', '.webp']:
            k = ['ffmpeg', '-y', '-loop', '1', '-i', gy, '-i', sy, '-c:v', 'libx264', '-tune', 'stillimage', '-c:a', 'aac', '-b:a', '192k', '-pix_fmt', 'yuv420p', '-shortest', cy]
        else:
            k = ['ffmpeg', '-y', '-i', gy, '-i', sy, '-c:v', 'copy', '-map', '0:v:0', '-map', '1:a:0', '-shortest', cy]
        subprocess.run(k, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return jsonify({"basarili": True, "dosya": ad})
    except Exception as e: return jsonify({"basarili": False, "hata": str(e)})

@app.route('/api/kirp', methods=['POST'])
def api_kirp():
    d = request.files['dosya']; bas = request.form.get('bas', '0'); bit = request.form.get('bit', '10'); uid = str(uuid.uuid4())[:8]
    uz = os.path.splitext(d.filename)[1].lower(); gy = os.path.join(UPLOAD_FOLDER, f"in_{uid}{uz}"); ad = f"kesim_{uid}{uz}"; d.save(gy)
    try:
        subprocess.run(['ffmpeg', '-y', '-i', gy, '-ss', bas, '-to', bit, '-c', 'copy', os.path.join(UPLOAD_FOLDER, ad)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return jsonify({"basarili": True, "dosya": ad})
    except Exception as e: return jsonify({"basarili": False, "hata": str(e)[:80]})

@app.route('/api/ses-efekt', methods=['POST'])
def api_ses_efekt():
    s = request.files['ses']; tur = request.form.get('tur', 'slowed'); uid = str(uuid.uuid4())[:8]
    sy = os.path.join(UPLOAD_FOLDER, f"ef_{uid}_{s.filename}"); ad = f"{tur}_{uid}.mp3"; s.save(sy)
    f = "asetrate=44100*0.85,aresample=44100,aecho=0.8:0.88:60:0.4" if tur == 'slowed' else ("asetrate=44100*1.20,aresample=44100" if tur == 'spedup' else "bass=g=12:f=110:w=0.6")
    try:
        subprocess.run(['ffmpeg', '-y', '-i', sy, '-af', f, '-b:a', '192k', os.path.join(UPLOAD_FOLDER, ad)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return jsonify({"basarili": True, "dosya": ad})
    except Exception as e: return jsonify({"basarili": False, "hata": str(e)})

@app.route('/api/video-arac', methods=['POST'])
def api_video_arac():
    v = request.files['video']; tur = request.form.get('tur', 'sikistir'); uid = str(uuid.uuid4())[:8]
    vy = os.path.join(UPLOAD_FOLDER, f"va_{uid}_{v.filename}"); v.save(vy)
    try:
        if tur == 'gif':
            ad = f"anim_{uid}.gif"; k = ['ffmpeg', '-y', '-t', '10', '-i', vy, '-vf', 'fps=12,scale=480:-1:flags=lanczos', os.path.join(UPLOAD_FOLDER, ad)]
        elif tur == 'ters':
            ad = f"ters_{uid}.mp4"; k = ['ffmpeg', '-y', '-i', vy, '-vf', 'reverse', '-af', 'areverse', os.path.join(UPLOAD_FOLDER, ad)]
        else:
            ad = f"kucuk_{uid}.mp4"; k = ['ffmpeg', '-y', '-i', vy, '-vcodec', 'libx264', '-crf', '28', '-preset', 'fast', os.path.join(UPLOAD_FOLDER, ad)]
        subprocess.run(k, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return jsonify({"basarili": True, "dosya": ad})
    except Exception as e: return jsonify({"basarili": False, "hata": str(e)})

@app.route('/api/foto-arac', methods=['POST'])
def api_foto_arac():
    ft = request.files['foto']; uid = str(uuid.uuid4())[:8]
    fy = os.path.join(UPLOAD_FOLDER, f"ft_{uid}_{ft.filename}"); ft.save(fy)
    try:
        hedef = request.form.get('hedef', 'jpg'); ad = f"opt_{uid}.{hedef}"
        Image.open(fy).convert("RGB").save(os.path.join(UPLOAD_FOLDER, ad), optimize=True, quality=75)
        return jsonify({"basarili": True, "dosya": ad})
    except Exception as e: return jsonify({"basarili": False, "hata": str(e)})

@app.route('/api/qr', methods=['POST'])
def api_qr():
    veri = request.json; metin = veri.get('metin', '').strip().lstrip('@'); tur = veri.get('tur', 'link'); sl = chr(47)
    if tur == 'ig': metin = "https:" + sl + sl + "www.instagram" + ".com" + sl + metin + sl
    elif tur == 'tt': metin = "https:" + sl + sl + "www.tiktok" + ".com" + sl + "@" + metin
    elif tur == 'wp': metin = "https:" + sl + sl + "wa" + ".me" + sl + ''.join(filter(str.isdigit, metin))
    elif not metin.startswith(('http://', 'https://')) and '.' in metin and ' ' not in metin: metin = "https:" + sl + sl + metin
    uid = str(uuid.uuid4())[:8]; ad = f"qr_{uid}.png"
    try:
        qrcode.make(metin).save(os.path.join(UPLOAD_FOLDER, ad))
        return jsonify({"basarili": True, "dosya": ad})
    except Exception as e: return jsonify({"basarili": False, "hata": str(e)})

@app.route('/api/kapak', methods=['POST'])
def api_kapak():
    uid = str(uuid.uuid4())[:8]; ad = f"kapak_{uid}.jpg"
    try:
        with yt_dlp.YoutubeDL({'quiet': True, 'noplaylist': True}) as ydl: thumb = ydl.extract_info(request.json.get('url', ''), download=False).get('thumbnail')
        req = urllib.request.Request(thumb, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as r, open(os.path.join(UPLOAD_FOLDER, ad), 'wb') as o: o.write(r.read())
        return jsonify({"basarili": True, "dosya": ad})
    except Exception as e: return jsonify({"basarili": False, "hata": str(e)[:80]})

@app.route('/api/donustur', methods=['POST'])
def api_donustur():
    d = request.files['dosya']; hedef = request.form.get('hedef', 'mp4'); uid = str(uuid.uuid4())[:8]
    gy = os.path.join(UPLOAD_FOLDER, f"c_{uid}_{d.filename}"); ad = f"yeni_{uid}.{hedef}"; d.save(gy)
    try:
        subprocess.run(['ffmpeg', '-y', '-i', gy, os.path.join(UPLOAD_FOLDER, ad)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return jsonify({"basarili": True, "dosya": ad})
    except Exception as e: return jsonify({"basarili": False, "hata": str(e)})

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

