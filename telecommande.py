#!/usr/bin/env python3
"""TÉLÉCOMMANDE UNIVERSELLE pour télés et box connectées au Wi-Fi

Sur iPhone : tourne dans l'app gratuite a-Shell, voir le README.
Ailleurs   : python3 telecommande.py, puis ouvre l'adresse affichée.
Aucune dépendance à installer.
"""
import base64, concurrent.futures as cf, hashlib, ipaddress, json, os, queue, re
import secrets, select, socket, ssl, struct, subprocess, sys, threading, time
import urllib.error, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8917
IPHONE = sys.platform == "ios" or "a-Shell" in sys.executable + sys.prefix + os.environ.get("APPDIR", "")
# Sur iPhone, seul le dossier Documents est accessible en écriture.
DIR = os.path.join(os.path.expanduser("~"), "Documents") if IPHONE else os.path.expanduser("~")
STORE = os.path.join(DIR, ".telecommande_ecrans.json")
APP = "Telecommande"
DIG = "0123456789"

PAGE = r"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<meta name="apple-mobile-web-app-title" content="Télécommande">
<meta name="theme-color" content="#101214">
<link rel="apple-touch-icon" href="data:image/png;base64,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">
<title>Télécommande</title>
<style>[hidden]{display:none!important}
:root{--bg:#101214;--k:#22262a;--k2:#30363b;--t:#f3f1ec;--m:#a3a9ae;--a:#f2b84b;--r:#f0705f}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;background:var(--bg);color:var(--t);font:16px/1.35 system-ui,-apple-system,Roboto,sans-serif}
body{max-width:430px;margin:auto;padding:calc(12px + env(safe-area-inset-top)) 18px calc(24px + env(safe-area-inset-bottom))}
button{font:inherit;color:inherit;background:var(--k);border:0;border-radius:16px;min-height:52px;padding:0 8px;cursor:pointer;touch-action:manipulation;user-select:none;-webkit-user-select:none}
button:active,button.on{background:var(--k2)}
button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--a);outline-offset:2px}
svg{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;display:block;margin:auto;pointer-events:none}
header{display:flex;justify-content:space-between;align-items:center;gap:10px}
header button{width:56px;flex:none}
#st{flex:1;text-align:center;color:var(--m);font-size:14px;min-height:38px;display:flex;align-items:center;justify-content:center}
#st.err{color:var(--r)}
[data-k=power]{color:var(--r)}
.row{display:grid;gap:10px;margin-top:12px}
.c3{grid-template-columns:repeat(3,1fr)}.c4{grid-template-columns:repeat(4,1fr)}.c5{grid-template-columns:repeat(5,1fr)}
.sm{font-size:14px}
#fav{display:flex;gap:8px;overflow-x:auto;margin:12px -18px 0;padding:0 18px 4px;scrollbar-width:none}
#fav::-webkit-scrollbar{display:none}
#fav button{flex:none;padding:0 16px;min-height:44px;border-radius:22px}
.mid{display:grid;grid-template-columns:58px 1fr 58px;gap:14px;margin-top:14px;align-items:stretch}
.rock{display:flex;flex-direction:column;background:var(--k);border-radius:29px;overflow:hidden}
.rock button{flex:1;border-radius:0;font-size:24px}
.rock span{text-align:center;font-size:13px;color:var(--m)}
.pad{position:relative;width:100%;max-width:236px;aspect-ratio:1;margin:auto;border-radius:50%;background:var(--k);display:grid;grid-template:repeat(3,1fr)/repeat(3,1fr);overflow:hidden}
.pad button{background:none;border-radius:20px;min-height:0;padding:0}
.pad button:active{background:var(--k2)}
.pad [data-k=up]{grid-area:1/2}.pad [data-k=left]{grid-area:2/1}.pad [data-k=right]{grid-area:2/3}.pad [data-k=down]{grid-area:3/2}
.pad [data-k=ok]{grid-area:2/2;background:var(--a);color:#1b1404;font-weight:700;font-size:20px;border-radius:50%}
.num button{font-size:22px}
[data-k=rec]{color:var(--r)}
[data-k].no{opacity:.35}
body.learn #gear{background:var(--a);color:#1b1404}
#diag{margin-top:12px;padding:12px 14px;border-radius:14px;background:var(--k);font-size:13px;color:var(--m);overflow-wrap:anywhere;user-select:text;-webkit-user-select:text}body.learn #diag,body.learn #pad,body.learn #fav{display:none}
.d{display:flex;gap:10px;align-items:center;margin-top:10px}.d>span{flex:1;min-width:0;overflow-wrap:anywhere}.d small{display:block;color:var(--m)}#set button{min-height:44px;padding:0 14px}#set .big{width:100%;margin-top:12px;background:var(--a);color:#1b1404;font-weight:600}#set h2{font-size:16px;margin:22px 0 0}#set h2:first-child{margin:0}#set select,#set input,dialog input{width:100%;margin-top:8px}#fav button.on{background:var(--a);color:#1b1404}button:disabled{opacity:.6}
#set{display:none;margin-top:14px;padding:16px;background:var(--k);border-radius:18px}
body.learn #set{display:block}
#set p{margin:0 0 12px}
#set label{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:10px}
select,input{font:inherit;color:var(--t);background:var(--bg);border:1px solid #4a5157;border-radius:10px;min-height:44px;padding:0 10px;min-width:0}
#set button{background:var(--k2)}
.f{display:grid;grid-template-columns:1fr 74px 44px;gap:8px;margin-top:8px}
.f button{min-height:44px}
dialog{border:0;border-radius:20px;background:var(--k);color:var(--t);max-width:340px;width:calc(100% - 40px);padding:22px;text-align:center}
dialog::backdrop{background:#000b}
dialog h2{margin:0 0 8px;font-size:20px}dialog p{margin:0 0 18px;color:var(--m)}
dialog button{background:var(--k2);width:100%;margin-top:8px}
</style></head><body>
<header>
<button data-k="power" aria-label="Marche arrêt"><svg viewBox="0 0 24 24"><path d="M12 3v9M6.5 6.8a8 8 0 1 0 11 0"/></svg></button>
<div id="st" role="status">Connexion…</div>
<button id="gear" aria-label="Écrans et réglages"><svg viewBox="0 0 24 24"><path d="M4 7h9M19 7h1M4 17h1M11 17h9"/><circle cx="16" cy="7" r="2.6"/><circle cx="8" cy="17" r="2.6"/></svg></button>
</header>
<section id="set"><h2>Mes écrans</h2><div id="mine"></div>
<h2>Ajouter un écran</h2><button class="big" id="scan">Chercher sur le Wi-Fi</button><div id="found" role="status"></div>
<h2>Ajouter avec son adresse IP</h2><select id="mt" aria-label="Type d'appareil"></select><input id="mi" inputmode="decimal" placeholder="192.168.1.20" aria-label="Adresse IP"><button style="width:100%;margin-top:8px" id="madd">Associer</button><p style="margin:18px 0 0;color:var(--m);font-size:13px">Version 6</p></section>
<div id="fav" aria-label="Écran à piloter"></div>
<div id="diag" hidden></div>
<main id="pad">
<div class="row c3 sm"><button data-k="home">Accueil</button><button data-k="guide">Guide</button><button data-k="menu">Menu</button></div>
<div class="mid">
<div class="rock"><button data-k="volup" data-h aria-label="Volume plus">+</button><span>Vol</span><button data-k="voldn" data-h aria-label="Volume moins">−</button></div>
<div class="pad">
<button data-k="up" data-h aria-label="Haut"><svg viewBox="0 0 24 24"><path d="m6 15 6-6 6 6"/></svg></button>
<button data-k="left" data-h aria-label="Gauche"><svg viewBox="0 0 24 24"><path d="m15 6-6 6 6 6"/></svg></button>
<button data-k="ok">OK</button>
<button data-k="right" data-h aria-label="Droite"><svg viewBox="0 0 24 24"><path d="m9 6 6 6-6 6"/></svg></button>
<button data-k="down" data-h aria-label="Bas"><svg viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></svg></button></div>
<div class="rock"><button data-k="chup" data-h aria-label="Chaîne suivante">+</button><span>Ch</span><button data-k="chdn" data-h aria-label="Chaîne précédente">−</button></div>
</div>
<div class="row c3 sm"><button data-k="back">Retour</button><button data-k="mute">Muet</button><button data-k="info">Info</button></div>
<div class="row c5">
<button data-k="rew" aria-label="Retour rapide"><svg viewBox="0 0 24 24"><path d="m11 6-7 6 7 6zM20 6l-7 6 7 6z"/></svg></button>
<button data-k="play" aria-label="Lecture pause"><svg viewBox="0 0 24 24"><path d="m4 6 8 6-8 6zM16 6v12M20 6v12"/></svg></button>
<button data-k="stop" aria-label="Stop"><svg viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="1"/></svg></button>
<button data-k="ff" aria-label="Avance rapide"><svg viewBox="0 0 24 24"><path d="m4 6 7 6-7 6zM13 6l7 6-7 6z"/></svg></button>
<button data-k="rec" aria-label="Enregistrer le programme"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="6" fill="currentColor"/></svg></button>
</div>
<div class="row c3 num" id="num"></div>
</main>
<dialog id="dlg"><h2 id="dt"></h2><p id="dp" role="status"></p><input id="ds" autocomplete="off" autocapitalize="characters" autocorrect="off"><button id="dv">Valider</button><button id="dx">Fermer</button></dialog>
<script>
var $=function(i){return document.getElementById(i)},D=[],cur=null,held=null,run=0;
try{cur=localStorage.getItem("ecran")}catch(e){}
var wait=function(ms){return new Promise(function(r){setTimeout(r,ms)})};
"1234567890".split("").forEach(function(n){var b=document.createElement("button");b.dataset.k="n"+n;b.textContent=n;if(n=="0")b.style.gridColumn=2;$("num").append(b)});
function msg(t,e){$("st").textContent=t;$("st").className=e?"err":""}
function el(t,x,c){var n=document.createElement(t);if(x!=null)n.textContent=x;if(c)n.className=c;return n}
async function api(p,body,ms){
  var c=new AbortController(),t=setTimeout(function(){c.abort()},ms||9000),r;
  try{r=await fetch("/api/"+p,{method:body?"POST":"GET",headers:{"X-Remote":"1"},body:body?JSON.stringify(body):undefined,signal:c.signal});
    var j=await r.json();if(!r.ok)throw{m:j.error||"Demande refusée",d:j.detail};return j}
  catch(e){throw e.m?e:{m:"La télécommande s'est arrêtée. Rouvre-la avec son icône."}}
  finally{clearTimeout(t)}}
function diag(t){$("diag").hidden=!t;$("diag").textContent=t?"Diagnostic : "+t:""}
function dev(){return D.find(function(d){return d.id==cur})}
function paint(){var d=dev();$("fav").textContent="";
  D.forEach(function(x){var b=el("button",x.name,x.id==cur?"on":"");b.setAttribute("aria-pressed",x.id==cur);b.onclick=function(){pick(x.id)};$("fav").append(b)});
  document.querySelectorAll("[data-k]").forEach(function(b){b.classList.toggle("no",!d||d.keys.indexOf(b.dataset.k)<0)});
  $("mine").textContent=D.length?"":"Aucun pour l'instant.";
  D.forEach(function(x){var r=el("div",null,"d"),s=el("span",x.name),b=el("button","Retirer");s.append(el("small",x.label+", "+x.ip));
    b.onclick=async function(){try{await api("remove",{id:x.id});await load()}catch(e){msg(e.m,1)}};r.append(s,b);$("mine").append(r)})}
function pick(i){cur=i;try{localStorage.setItem("ecran",i)}catch(e){}diag();paint();idle()}
function idle(){var d=dev();msg(d?d.name:"Ajoute un écran pour commencer")}
function settings(on){document.body.classList.toggle("learn",on);on?msg("Écrans"):idle()}
async function load(){try{var s=await api("state");D=s.devices;if(!dev())cur=D.length?D[0].id:null;
    if(!$("mt").options.length)Object.keys(s.types).forEach(function(k){var o=el("option",s.types[k]);o.value=k;$("mt").append(o)});
    paint();if(!document.body.classList.contains("learn"))idle();return true}catch(e){msg(e.m,1)}}
async function send(k){var d=dev();if(!d){msg("Ajoute d'abord un écran",1);return false}
  if(d.keys.indexOf(k)<0){msg("Touche absente sur "+d.name,1);return false}
  try{var r=await api("send",{id:d.id,key:k},20000);msg(r.note||d.name);diag();return true}catch(e){msg(e.m,1);diag(e.d);return false}}
document.querySelectorAll("[data-k]").forEach(function(b){var k=b.dataset.k,ptr=0;
  b.addEventListener("contextmenu",function(e){e.preventDefault()});
  if(b.hasAttribute("data-h")){
    b.addEventListener("pointerdown",async function(){ptr=1;var me=held={};if(!await send(k))return;await wait(350);while(held===me){if(!await send(k))break;await wait(110)}});
    ["pointerup","pointercancel","pointerleave"].forEach(function(n){b.addEventListener(n,function(){held=null})})}
  b.addEventListener("click",function(){if(ptr){ptr=0;return}send(k)})});
addEventListener("blur",function(){held=null});
async function pair(t,ip,name,secret){var me=++run,q=["samsung","lg"].indexOf(t)>=0;
  $("dt").textContent=name;$("dp").textContent=q?"Regarde la télé et accepte la demande avec sa télécommande.":"Association en cours, jusqu'à 20 secondes la première fois…";
  $("ds").hidden=$("dv").hidden=true;$("dx").textContent="Annuler";if(!$("dlg").open)$("dlg").showModal();
  try{var r=await api("pair",{type:t,ip:ip,name:name,secret:secret||""},45000);
    if(r.ok){await load();pick(r.id)}
    if(run!==me)return;
    if(r.need){$("dp").textContent=r.hint;$("ds").value="";$("ds").placeholder=r.need;$("ds").setAttribute("aria-label",r.need);$("ds").hidden=$("dv").hidden=false;$("ds").focus();
      $("dv").onclick=function(){var v=$("ds").value.trim();if(v)pair(t,ip,name,v)};return}
    $("dp").textContent="C'est prêt.";$("found").textContent="";$("dx").textContent="Fermer"
  }catch(e){if(run===me){$("dp").textContent=e.m;diag(e.d);if(e.d)$("dp").textContent+=" ["+e.d+"]";$("dx").textContent="Fermer"}}}
$("dx").onclick=function(){$("dlg").close()};
$("dlg").addEventListener("close",function(){run++;if($("dp").textContent=="C'est prêt.")settings(false)});
$("scan").onclick=async function(){var b=this;b.disabled=true;$("found").textContent="Recherche en cours, environ 15 secondes…";
  try{var r=await api("scan",{},60000);$("found").textContent=r.found.length?"":"Rien trouvé. Allume l'écran, vérifie le Wi-Fi, accepte l'accès au réseau local si l'iPhone le demande, puis réessaie.";
    r.found.forEach(function(f){var d=el("div",null,"d"),s=el("span",f.name),a=el("button","Associer");s.append(el("small",f.label+", "+f.ip));a.onclick=function(){pair(f.type,f.ip,f.name)};d.append(s,a);$("found").append(d)})}
  catch(e){$("found").textContent=e.m}b.disabled=false};
$("madd").onclick=function(){var s=$("mt"),i=$("mi").value.trim();if(!i){$("mi").focus();return}pair(s.value,i,s.options[s.selectedIndex].text)};
$("gear").onclick=function(){settings(!document.body.classList.contains("learn"))};
document.addEventListener("visibilitychange",function(){if(!document.hidden)back()});
async function back(){for(var i=0;i<5;i++){if(await load())return;await wait(1000)}}
load().then(function(ok){if(ok&&!D.length)settings(true)});
</script></body></html>
"""


class Erreur(Exception):
    """Message destiné à l'utilisateur."""


# ---------------------------------------------------------------- outils réseau
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http(url, data=None, headers=None, timeout=3):
    r = urllib.request.Request(url, data=data, headers=headers or {})
    with _opener.open(r, timeout=timeout) as f:
        return f.read(300000).decode("utf-8", "replace")


def tls():
    # Les télés utilisent un certificat auto-signé : impossible à vérifier.
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    c.check_hostname = False
    c.verify_mode = ssl.CERT_NONE
    try:
        c.set_ciphers("DEFAULT:@SECLEVEL=0")
    except ssl.SSLError:
        pass
    return c


class Flux:
    """Connexion lisible et inscriptible depuis deux tâches à la fois, avec ou sans TLS."""

    def __init__(self, s):
        self.s, self.buf, self.lock, self.timeout = s, b"", threading.Lock(), 5
        s.setblocking(False)

    def _io(self, fn, end):
        while True:
            w = False
            try:
                with self.lock:
                    return fn()
            except (ssl.SSLWantReadError, BlockingIOError):
                pass
            except ssl.SSLWantWriteError:
                w = True
            left = 1 if end is None else end - time.time()
            if left <= 0:
                raise TimeoutError
            try:
                select.select([self.s], [self.s] if w else [], [], min(left, 1))
            except ValueError:
                raise OSError("fermé")

    def _more(self, end):
        d = self._io(lambda: self.s.recv(65536), end)
        if not d:
            raise OSError("fermé par l'appareil")
        self.buf += d

    def _end(self):
        return None if self.timeout is None else time.time() + self.timeout

    def read(self, n):
        end = self._end()
        while len(self.buf) < n:
            self._more(end)
        o, self.buf = self.buf[:n], self.buf[n:]
        return o

    def readline(self):
        end = self._end()
        while b"\n" not in self.buf:
            if len(self.buf) > 20000:
                raise OSError("réponse inattendue")
            self._more(end)
        return self.read(self.buf.index(b"\n") + 1)

    def write(self, b):
        end = time.time() + 5
        while b:
            try:
                b = b[self._io(lambda: self.s.send(b), end):]
            except ValueError:
                raise OSError("fermé")

    def close(self):
        try:
            self.s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.s.close()


class WS:
    """Petit client WebSocket, sans dépendance."""

    def __init__(self, url, timeout=5):
        u = urllib.parse.urlsplit(url)
        s = socket.create_connection((u.hostname, u.port), timeout)
        try:
            if u.scheme == "wss":
                s = tls().wrap_socket(s)
            key = base64.b64encode(os.urandom(16)).decode()
            path = (u.path or "/") + ("?" + u.query if u.query else "")
            self.f = f = Flux(s)
            f.timeout = timeout
            f.write((f"GET {path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\n"
                     f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
            top = f.readline()
            if b" 101 " not in top:
                raise OSError("WebSocket refusé : " + top.decode("latin1").strip()[:60])
            while f.readline().strip():
                pass
        except BaseException:
            s.close()
            raise
        f.timeout = None
        self.q, self.open, self.lock = queue.Queue(), True, threading.Lock()
        threading.Thread(target=self._read, daemon=True).start()

    def _n(self, n):
        return self.f.read(n)

    def _read(self):
        buf = b""
        try:
            while True:
                a, b = self._n(2)
                n = b & 127
                if n == 126:
                    n = struct.unpack(">H", self._n(2))[0]
                elif n == 127:
                    n = struct.unpack(">Q", self._n(8))[0]
                if n > 4000000:
                    break
                d, op = self._n(n), a & 15
                if op == 8:
                    break
                if op == 9:
                    self._send(10, d)
                elif op in (0, 1, 2):
                    buf += d
                    if a & 128:
                        self.q.put(buf.decode("utf-8", "replace"))
                        buf = b""
        except (OSError, ValueError):
            pass
        self.open = False
        self.q.put(None)

    def _send(self, op, d):
        m, n = os.urandom(4), len(d)
        h = bytes([128 | op]) + (bytes([128 | n]) if n < 126 else b"\xfe" + struct.pack(">H", n))
        with self.lock:
            self.f.write(h + m + bytes(c ^ m[i % 4] for i, c in enumerate(d)))

    def send(self, t):
        if not self.open:
            raise OSError("fermé")
        self._send(1, t.encode())

    def recv(self, timeout):
        try:
            m = self.q.get(timeout=max(0.01, timeout))
        except queue.Empty:
            raise TimeoutError
        if m is None:
            raise OSError("fermé")
        return m

    def close(self):
        self.open = False
        self.f.close()


def wake(mac):
    raw = bytes.fromhex(re.sub("[^0-9a-fA-F]", "", mac))
    if len(raw) != 6:
        return
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for _ in range(3):
            s.sendto(b"\xff" * 6 + raw * 16, ("255.255.255.255", 9))


def find_mac(ip):
    if IPHONE:
        return ""
    try:
        out = subprocess.run(["arp", "-a"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    for line in out.splitlines():
        if re.search(r"(?<![\d.])" + re.escape(ip) + r"(?![\d.])", line):
            m = re.search(r"(?:[0-9a-fA-F]{1,2}[:-]){5}[0-9a-fA-F]{1,2}", line)
            if m:
                return ":".join(p.zfill(2) for p in re.split("[:-]", m.group()))
    return ""


def my_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


# ---------------------------------------------------------------- pilotes
class Pilote:
    label, secret, hint = "", None, ""

    def __init__(self, d):
        self.d, self.ip, self.lock = d, d["ip"], threading.Lock()

    def pair(self, secret):
        """Renvoie True si terminé, False si un code est attendu."""
        return True

    def send(self, k):
        raise NotImplementedError

    def code(self, k):
        c = self.KEYS.get(k)
        if c is None:
            raise Erreur("Cette touche n'existe pas sur cet appareil")
        return c

    def close(self):
        pass


class Samsung(Pilote):
    label = "Samsung"
    KEYS = dict(power="KEY_POWER", home="KEY_HOME", guide="KEY_GUIDE", menu="KEY_MENU", volup="KEY_VOLUP",
                voldn="KEY_VOLDOWN", chup="KEY_CHUP", chdn="KEY_CHDOWN", up="KEY_UP", down="KEY_DOWN",
                left="KEY_LEFT", right="KEY_RIGHT", ok="KEY_ENTER", back="KEY_RETURN", mute="KEY_MUTE",
                info="KEY_INFO", rew="KEY_REWIND", play="KEY_PLAY_BACK", stop="KEY_STOP", ff="KEY_FF",
                rec="KEY_REC", **{"n" + n: "KEY_" + n for n in DIG})
    ws = None

    def connect(self, wait):
        name = base64.b64encode(APP.encode()).decode()
        q = "/api/v2/channels/samsung.remote.control?name=" + urllib.parse.quote(name)
        tok = self.d.get("token")
        try:
            ws = WS(f"wss://{self.ip}:8002{q}" + (f"&token={tok}" if tok else ""))
        except OSError:
            ws = WS(f"ws://{self.ip}:8001{q}")
        end = time.time() + wait
        try:
            while True:
                m = json.loads(ws.recv(end - time.time()))
                e = m.get("event")
                if e == "ms.channel.connect":
                    t = (m.get("data") or {}).get("token")
                    if t and str(t) != tok:
                        self.d["token"] = str(t)
                        save()
                    self.ws = ws
                    return
                if e in ("ms.channel.unauthorized", "ms.channel.timeOut"):
                    raise Erreur("La télé a refusé. Autorise « Telecommande » dans ses réglages de connexion.")
        except BaseException:
            ws.close()
            raise

    def pair(self, secret):
        try:
            i = json.loads(http(f"http://{self.ip}:8001/api/v2/"))["device"]
            self.d["mac"] = i.get("wifiMac") or find_mac(self.ip)
        except (OSError, ValueError, KeyError):
            self.d["mac"] = find_mac(self.ip)
        self.connect(35)
        return True

    def send(self, k):
        c = self.code(k)
        msg = json.dumps({"method": "ms.remote.control", "params": {
            "Cmd": "Click", "DataOfCmd": c, "Option": "false", "TypeOfRemote": "SendRemoteKey"}})
        if not (self.ws and self.ws.open):
            self.connect(6)
        self.ws.send(msg)

    def close(self):
        if self.ws:
            self.ws.close()


class LG(Pilote):
    label = "LG"
    KEYS = dict(home="HOME", guide="GUIDE", menu="MENU", volup="VOLUMEUP", voldn="VOLUMEDOWN", chup="CHANNELUP",
                chdn="CHANNELDOWN", up="UP", down="DOWN", left="LEFT", right="RIGHT", ok="ENTER", back="BACK",
                mute="MUTE", info="INFO", rew="REWIND", play="PLAY", stop="STOP", ff="FASTFORWARD", rec="RECORD",
                power="", **{"n" + n: n for n in DIG})
    PERMS = ["LAUNCH", "CONTROL_AUDIO", "CONTROL_DISPLAY", "CONTROL_POWER", "CONTROL_TV_SCREEN",
             "CONTROL_INPUT_JOYSTICK", "CONTROL_INPUT_MEDIA_PLAYBACK", "CONTROL_INPUT_MEDIA_RECORDING",
             "CONTROL_INPUT_TV", "CONTROL_INPUT_TEXT", "CONTROL_MOUSE_AND_KEYBOARD", "READ_INSTALLED_APPS",
             "READ_INPUT_DEVICE_LIST", "READ_POWER_STATE"]
    ws = ptr = None

    def ask(self, uri):
        self.ws.send(json.dumps({"id": "r1", "type": "request", "uri": uri, "payload": {}}))
        end = time.time() + 5
        while True:
            m = json.loads(self.ws.recv(end - time.time()))
            if m.get("id") == "r1":
                if m.get("type") == "error":
                    raise Erreur("La télé refuse cette commande")
                return m.get("payload") or {}

    def connect(self, wait):
        self.close()
        try:
            ws = WS(f"wss://{self.ip}:3001/")
        except OSError:
            ws = WS(f"ws://{self.ip}:3000/")
        p = {"forcePairing": False, "pairingType": "PROMPT",
             "manifest": {"manifestVersion": 1, "appVersion": "1.1", "permissions": self.PERMS}}
        if self.d.get("token"):
            p["client-key"] = self.d["token"]
        ws.send(json.dumps({"id": "reg", "type": "register", "payload": p}))
        end = time.time() + wait
        try:
            while True:
                m = json.loads(ws.recv(end - time.time()))
                if m.get("type") == "registered":
                    self.d["token"] = m["payload"]["client-key"]
                    save()
                    break
                if m.get("type") == "error":
                    raise Erreur("La télé a refusé l'association")
            self.ws = ws
            self.ptr = WS(self.ask("ssap://com.webos.service.networkinput/getPointerInputSocket")["socketPath"])
        except BaseException:
            ws.close()
            raise

    def pair(self, secret):
        self.connect(35)
        self.d["mac"] = find_mac(self.ip)
        return True

    def send(self, k):
        c = self.code(k)
        if not (self.ws and self.ws.open and self.ptr and self.ptr.open):
            self.connect(6)
        if k == "power":
            self.ask("ssap://system/turnOff")
        else:
            self.ptr.send(f"type:button\nname:{c}\n\n")

    def close(self):
        for w in (self.ptr, self.ws):
            if w:
                w.close()


class Orange(Pilote):
    label = "Décodeur Orange"
    KEYS = dict(power=116, menu=139, home=139, volup=115, voldn=114, chup=402, chdn=403, up=103, down=108, left=105,
                right=106, ok=352, back=158, mute=113, rew=168, play=164, ff=159, rec=167,
                **{"n" + n: 512 + int(n) for n in DIG})

    def cmd(self, q):
        r = json.loads(http(f"http://{self.ip}:8080/remoteControl/cmd?{q}", timeout=4))["result"]
        if str(r.get("responseCode")) != "0":
            raise Erreur("Le décodeur a refusé la commande")
        return r

    def pair(self, secret):
        self.cmd("operation=10")
        return True

    def send(self, k):
        self.cmd(f"operation=01&key={self.code(k)}&mode=0")


class Freebox(Pilote):
    label, secret = "Freebox", "Code télécommande"
    hint = "Freebox Révolution et anciennes : le code est sur l'écran, dans Réglages, Système, Informations."
    KEYS = dict(power="power", home="home", volup="vol_inc", voldn="vol_dec", chup="prgm_inc", chdn="prgm_dec",
                up="up", down="down", left="left", right="right", ok="ok", back="red", mute="mute", rew="bwd",
                play="play", ff="fwd", rec="rec", **{"n" + n: n for n in DIG})

    def pair(self, secret):
        if not secret:
            return False
        if not re.fullmatch(r"\d{4,12}", secret):
            raise Erreur("Le code ne contient que des chiffres")
        self.d["token"] = secret
        self.send("volup")
        self.send("voldn")
        return True

    def send(self, k):
        try:
            http(f"http://{self.ip}/pub/remote_control?code={self.d['token']}&key={self.code(k)}")
        except urllib.error.HTTPError as e:
            raise Erreur("Code télécommande refusé" if e.code == 403 else "La Freebox a refusé la commande")


class Sony(Pilote):
    label, secret = "Sony Bravia", "Clé pré-partagée"
    hint = "Sur la télé : Réseau, Réseau domestique, Contrôle IP. Choisis « Normal et clé pré-partagée » et crée une clé."
    KEYS = dict(power=["TvPower", "PowerOff"], home=["Home"], guide=["GGuide", "EPG"], menu=["ActionMenu", "Options"],
                volup=["VolumeUp"], voldn=["VolumeDown"], chup=["ChannelUp"], chdn=["ChannelDown"], up=["Up"],
                down=["Down"], left=["Left"], right=["Right"], ok=["Confirm", "DpadCenter"], back=["Return"],
                mute=["Mute"], info=["Display"], rew=["Rewind"], play=["Play"], stop=["Stop"], ff=["Forward"],
                rec=["Rec"], **{"n" + n: ["Num" + n] for n in DIG})

    def pair(self, secret):
        if not secret:
            return False
        if re.search(r"[\r\n]", secret) or not secret.isascii():
            raise Erreur("Clé non valide")
        body = {"method": "getRemoteControllerInfo", "id": 1, "params": [], "version": "1.0"}
        try:
            r = json.loads(http(f"http://{self.ip}/sony/system", json.dumps(body).encode(),
                                {"X-Auth-PSK": secret, "Content-Type": "application/json"}))
            self.d["codes"] = {c["name"]: c["value"] for c in r["result"][1]}
        except urllib.error.HTTPError:
            raise Erreur("Clé refusée par la télé")
        except (KeyError, IndexError):
            raise Erreur("Cette télé ne donne pas ses codes")
        self.d["token"] = secret
        return True

    def send(self, k):
        v = next((self.d["codes"][n] for n in self.code(k) if n in self.d["codes"]), None)
        if not v:
            raise Erreur("Cette touche n'existe pas sur cet appareil")
        x = ('<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
             's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body><u:X_SendIRCC '
             'xmlns:u="urn:schemas-sony-com:service:IRCC:1"><IRCCCode>' + v + "</IRCCCode></u:X_SendIRCC></s:Body></s:Envelope>")
        http(f"http://{self.ip}/sony/ircc", x.encode(), {
            "X-Auth-PSK": self.d["token"], "Content-Type": "text/xml; charset=UTF-8",
            "SOAPACTION": '"urn:schemas-sony-com:service:IRCC:1#X_SendIRCC"'})


class Philips(Pilote):
    label = "Philips"
    KEYS = dict(power="Standby", home="Home", menu="Options", volup="VolumeUp", voldn="VolumeDown", chup="ChannelStepUp",
                chdn="ChannelStepDown", up="CursorUp", down="CursorDown", left="CursorLeft", right="CursorRight",
                ok="Confirm", back="Back", mute="Mute", info="Info", rew="Rewind", play="PlayPause", stop="Stop",
                ff="FastForward", rec="Record", **{"n" + n: "Digit" + n for n in DIG})

    def pair(self, secret):
        for v in (6, 5, 1):
            try:
                http(f"http://{self.ip}:1925/{v}/system")
                self.d["api"] = v
                return True
            except urllib.error.HTTPError:
                pass
        raise Erreur("Ce modèle Philips demande un autre accès. Essaie « Android TV ».")

    def send(self, k):
        try:
            http(f"http://{self.ip}:1925/{self.d['api']}/input/key", json.dumps({"key": self.code(k)}).encode(),
                 {"Content-Type": "application/json"})
        except urllib.error.HTTPError:
            raise Erreur("Commande refusée. Sur ce modèle, essaie « Android TV ».")


class Roku(Pilote):
    label = "Roku"
    KEYS = dict(power="Power", home="Home", menu="Info", info="Info", volup="VolumeUp", voldn="VolumeDown",
                chup="ChannelUp", chdn="ChannelDown", up="Up", down="Down", left="Left", right="Right", ok="Select",
                back="Back", mute="VolumeMute", rew="Rev", play="Play", ff="Fwd",
                **{"n" + n: "Lit_" + n for n in DIG})

    def send(self, k):
        http(f"http://{self.ip}:8060/keypress/{self.code(k)}", b"")


# --- Android TV / Google TV : protocole « remote v2 », écrit sans dépendance ---
def der(tag, body):
    n = len(body)
    ln = bytes([n]) if n < 128 else bytes([128 | ((n.bit_length() + 7) // 8)]) + n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([tag]) + ln + body


def der_int(v):
    return der(2, v.to_bytes(v.bit_length() // 8 + 1, "big"))


def prime(bits):
    small = [p for p in range(3, 2000, 2) if all(p % q for q in range(3, int(p ** .5) + 1, 2))]
    while True:
        n = secrets.randbits(bits) | (3 << (bits - 2)) | 1
        if any(n % p == 0 for p in small) or (n - 1) % 65537 == 0:
            continue
        d, s = n - 1, 0
        while d % 2 == 0:
            d, s = d // 2, s + 1
        for _ in range(12):
            x = pow(secrets.randbelow(n - 3) + 2, d, n)
            if x in (1, n - 1):
                continue
            for _ in range(s - 1):
                x = x * x % n
                if x == n - 1:
                    break
            else:
                break
        else:
            return n


def pem(kind, body):
    b = base64.b64encode(body).decode()
    return f"-----BEGIN {kind}-----\n" + "\n".join(b[i:i + 64] for i in range(0, len(b), 64)) + f"\n-----END {kind}-----\n"


def make_cert(path):
    p, q = prime(1024), prime(1024)
    while p == q:
        q = prime(1024)
    n, e = p * q, 65537
    d = pow(e, -1, (p - 1) * (q - 1))
    key = der(0x30, b"".join(der_int(v) for v in (0, n, e, d, p, q, d % (p - 1), d % (q - 1), pow(q, -1, p))))
    alg = der(0x30, bytes.fromhex("06092a864886f70d01010b0500"))
    name = der(0x30, der(0x31, der(0x30, bytes.fromhex("0603550403") + der(12, b"atvremote"))))
    dates = der(0x30, der(0x17, b"240101000000Z") + der(0x17, b"490101000000Z"))
    spki = der(0x30, der(0x30, bytes.fromhex("06092a864886f70d0101010500")) +
               der(3, b"\0" + der(0x30, der_int(n) + der_int(e))))
    ext = der(0xa3, der(0x30, der(0x30, bytes.fromhex("0603551d13") + der(4, der(0x30, der(1, b"\xff"))))))
    tbs = der(0x30, der(0xa0, der_int(2)) + der_int(1000) + alg + name + dates + name + spki + ext)
    info = der(0x30, der(0x30, bytes.fromhex("0609608648016503040201" + "0500")) + der(4, hashlib.sha256(tbs).digest()))
    em = int.from_bytes(b"\0\1" + b"\xff" * (253 - len(info)) + b"\0" + info, "big")
    cert = der(0x30, tbs + alg + der(3, b"\0" + pow(em, d, n).to_bytes(256, "big")))
    with open(os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write(pem("RSA PRIVATE KEY", key) + pem("CERTIFICATE", cert))
    os.replace(path + ".tmp", path)


def rsa_numbers(cert):
    """Module et exposant (octets) de la clé publique d'un certificat DER."""
    def tlv(i):
        n, i = cert[i + 1], i + 2
        if n & 128:
            c = n & 127
            n, i = int.from_bytes(cert[i:i + c], "big"), i + c
        return i, i + n
    i = cert.find(bytes.fromhex("06092a864886f70d0101010500"))
    if i < 0:
        raise Erreur("Certificat de la télé non reconnu")
    a, _ = tlv(i + 13)
    a, _ = tlv(a + 1)
    a, b = tlv(a)
    c, d = tlv(b)
    return cert[a:b].lstrip(b"\0"), cert[c:d].lstrip(b"\0")


def varint(n):
    o = b""
    while n > 127:
        o, n = o + bytes([n & 127 | 128]), n >> 7
    return o + bytes([n])


def pb(*fields):
    """Encode des champs protobuf : (numéro, entier | octets)."""
    o = b""
    for k, v in fields:
        o += varint(k << 3) + varint(v) if isinstance(v, int) else varint(k << 3 | 2) + varint(len(v)) + v
    return o


def unpb(b):
    i, out = 0, {}

    def vi():
        nonlocal i
        n = s = 0
        while True:
            c = b[i]
            i += 1
            n |= (c & 127) << s
            s += 7
            if c < 128:
                return n
    while i < len(b):
        t = vi()
        w = t & 7
        if w == 0:
            v = vi()
        elif w in (1, 5):
            n = 8 if w == 1 else 4
            v, i = b[i:i + n], i + n
        elif w == 2:
            n = vi()
            v, i = b[i:i + n], i + n
        else:
            raise ValueError("protobuf")
        out[t >> 3] = v
    return out


class PBLink:
    def __init__(self, ip, port, cert):
        c = tls()
        c.load_cert_chain(cert)
        s = socket.create_connection((ip, port), 5)
        try:
            c = c.wrap_socket(s)
            self.f, self.cert = Flux(c), c.getpeercert(True)
        except BaseException:
            s.close()
            raise
        self.lock = threading.Lock()

    def send(self, b):
        with self.lock:
            self.f.write(varint(len(b)) + b)

    def recv(self):
        n = s = 0
        while True:
            c = self.f.read(1)[0]
            n |= (c & 127) << s
            s += 7
            if c < 128:
                break
        if n > 1000000:
            raise OSError("message trop long")
        return unpb(self.f.read(n))

    def close(self):
        self.f.close()


class Android(Pilote):
    label, secret = "Android TV / Google TV", "Code affiché sur la télé"
    hint = "Recopie le code à 6 caractères qui vient d'apparaître sur l'écran de la télé."
    KEYS = dict(power=26, home=3, guide=172, menu=82, volup=24, voldn=25, chup=166, chdn=167, up=19, down=20, left=21,
                right=22, ok=23, back=4, mute=164, info=165, rew=89, play=85, stop=86, ff=90, rec=130,
                **{"n" + n: 7 + int(n) for n in DIG})
    CERT = os.path.join(DIR, ".telecommande_android.pem")
    certlock = threading.Lock()
    link = pairing = None
    up = False

    def pair(self, secret):
        with Android.certlock:
            if not os.path.exists(self.CERT):
                make_cert(self.CERT)
        head = ((1, 2), (2, 200))
        if not secret:
            if self.pairing:
                self.pairing.close()
            p = self.pairing = PBLink(self.ip, 6467, self.CERT)
            p.f.timeout = 12
            enc = pb((1, 3), (2, 6))
            for msg, reply in (((10, pb((1, b"atvremote"), (2, APP.encode()))), 11),
                               ((20, pb((1, enc), (3, 1))), 20), ((30, pb((1, enc), (2, 1))), 31)):
                p.send(pb(*head, msg))
                m = p.recv()
                if m.get(2) != 200 or reply not in m:
                    raise Erreur("La télé a refusé l'association")
            return False
        code = secret.strip().upper().replace(" ", "")
        if not re.fullmatch("[0-9A-F]{6}", code):
            raise Erreur("Le code contient 6 caractères : chiffres et lettres de A à F")
        p = self.pairing
        if not p:
            raise Erreur("Association expirée. Recommence.")
        with open(self.CERT) as f:
            mine = ssl.PEM_cert_to_DER_cert("-----BEGIN CERTIFICATE-----" + f.read().split("-----BEGIN CERTIFICATE-----")[1])
        h = hashlib.sha256(b"".join(rsa_numbers(mine) + rsa_numbers(p.cert)) + bytes.fromhex(code[2:])).digest()
        if h[0] != int(code[:2], 16):
            raise Erreur("Code incorrect. Vérifie-le et valide à nouveau.")
        p.send(pb(*head, (40, pb((1, h)))))
        m = p.recv()
        p.close()
        self.pairing = None
        if m.get(2) != 200 or 41 not in m:
            raise Erreur("La télé a refusé le code. Recommence.")
        self.connect()
        return True

    def connect(self):
        self.close()
        try:
            l = PBLink(self.ip, 6466, self.CERT)
            l.f.timeout = 8
            self.link = l
            while not self.up:
                self.handle(l, l.recv())
        except ssl.SSLError:
            self.close()
            raise Erreur("Association perdue. Retire cet écran puis ajoute-le à nouveau.")
        except BaseException:
            self.close()
            raise
        l.f.timeout = None
        threading.Thread(target=self.read, args=(l,), daemon=True).start()

    def handle(self, l, m):
        if 1 in m:
            feats = unpb(m[1]).get(1, 0) & 611
            l.send(pb((1, pb((1, feats), (2, pb((3, 1), (4, b"1"), (5, b"atvremote"), (6, b"1.0.0")))))))
        elif 2 in m:
            l.send(pb((2, pb((1, 611)))))
        elif 8 in m:
            l.send(pb((9, pb((1, unpb(m[8]).get(1, 0))))))
        elif 40 in m:
            self.up = True

    def read(self, l):
        try:
            while True:
                self.handle(l, l.recv())
        except (OSError, ValueError, IndexError):
            pass
        if self.link is l:
            self.up = False

    def send(self, k):
        c = self.code(k)
        if not self.up:
            self.connect()
        self.link.send(pb((10, pb((1, c), (2, 3)))))

    def close(self):
        self.up = False
        if self.link:
            self.link.close()
            self.link = None


PILOTES = dict(samsung=Samsung, lg=LG, android=Android, orange=Orange, freebox=Freebox, sony=Sony,
               philips=Philips, roku=Roku)

# ---------------------------------------------------------------- appareils enregistrés
devices, live, pending = [], {}, {}
glock = threading.RLock()


def load():
    try:
        with open(STORE, encoding="utf-8") as f:
            devices[:] = [d for d in json.load(f) if d.get("type") in PILOTES]
    except FileNotFoundError:
        pass
    except (OSError, ValueError):
        print("Fichier des écrans illisible, je repars de zéro.")


def save():
    with glock:
        tmp = STORE + ".tmp"
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump(devices, f, ensure_ascii=False, indent=1)
        os.replace(tmp, STORE)


def public(d):
    return {"id": d["id"], "name": d["name"], "type": d["type"], "ip": d["ip"], "label": PILOTES[d["type"]].label,
            "keys": list(PILOTES[d["type"]].KEYS)}


def check_ip(ip):
    try:
        a = ipaddress.IPv4Address(ip)
    except ValueError:
        raise Erreur("Adresse IP non valide")
    if not a.is_private:
        raise Erreur("Seuls les appareils de la maison sont acceptés")
    return str(a)


def explain(e):
    if isinstance(e, Erreur):
        return str(e)
    if isinstance(e, urllib.error.HTTPError):
        return f"L'écran répond mais refuse cette touche (code {e.code})."
    if isinstance(e, (TimeoutError, cf.TimeoutError)):
        return "Pas de réponse. Vérifie que l'écran est allumé et accepte la demande qui s'affiche dessus."
    return "Écran injoignable. Vérifie qu'il est allumé et sur le même Wi-Fi."


def do_pair(b):
    t = b.get("type")
    if t not in PILOTES:
        raise Erreur("Type d'appareil inconnu")
    ip = check_ip(str(b.get("ip", "")))
    i, secret = f"{t}-{ip}", str(b.get("secret") or "")
    with glock:
        p = pending.get(i) if secret else None
        if not p:
            p = PILOTES[t]({"id": i, "type": t, "ip": ip})
            pending[i] = p
    p.d["name"] = str(b.get("name") or p.label)[:40]
    with p.lock:
        done = p.pair(secret)
    if not done:
        return {"need": p.secret, "hint": p.hint}
    with glock:
        pending.pop(i, None)
        old = live.pop(i, None)
        if old:
            old.close()
        devices[:] = [d for d in devices if d["id"] != i] + [p.d]
        live[i] = p
        save()
    return {"ok": True, "id": i}


def do_send(b):
    k = str(b.get("key"))
    with glock:
        d = next((d for d in devices if d["id"] == b.get("id")), None)
        if not d:
            raise Erreur("Cet écran n'est plus enregistré")
        p = live.setdefault(d["id"], None) or PILOTES[d["type"]](d)
        live[d["id"]] = p
    with p.lock:
        try:
            try:
                p.send(k)
            except (TimeoutError, cf.TimeoutError):
                raise
            except urllib.error.HTTPError:
                raise
            except OSError:          # liaison coupée pendant la veille : on renoue une fois
                p.close()
                p.send(k)
        except Erreur:
            raise
        except (OSError, TimeoutError, cf.TimeoutError):
            if k == "power" and d.get("mac"):
                try:
                    wake(d["mac"])
                except OSError:
                    raise Erreur("Écran éteint, et l'iPhone n'a pas pu le réveiller. Allume-le avec sa télécommande.")
                return {"ok": True, "note": "Réveil envoyé, patiente quelques secondes"}
            p.close()
            raise
    return {"ok": True}


PORTS = (80, 1925, 3000, 3001, 6466, 6467, 8001, 8002, 8060, 8080)


def detail(e, b):
    """Ligne technique à montrer en cas de panne. Ne contient aucun code ni mot de passe."""
    try:
        ip = check_ip(str(b.get("ip") or str(b.get("id", "")).split("-")[-1]))
        t = b.get("type") or str(b.get("id", "")).split("-")[0]
        with cf.ThreadPoolExecutor(10) as ex:
            up = [str(p) for p, o in zip(PORTS, ex.map(lambda p: is_open(ip, p, 1), PORTS)) if o]
        why = type(e).__name__ + (" " + str(e)[:90] if isinstance(e, OSError) else "")
        return f"{t} {ip} / touche {b.get('key', 'association')} / {why} / ports ouverts : {', '.join(up) or 'aucun'}"
    except Exception:
        return type(e).__name__


def do_remove(b):
    with glock:
        p = live.pop(b.get("id"), None)
        if p:
            p.close()
        devices[:] = [d for d in devices if d["id"] != b.get("id")]
        save()
    return {"ok": True}


# ---------------------------------------------------------------- recherche
def is_open(ip, port, t=0.5):
    try:
        socket.create_connection((ip, port), t).close()
        return True
    except OSError:
        return False


def identify(ip, port):
    try:
        if port == 8001:
            i = json.loads(http(f"http://{ip}:8001/api/v2/", timeout=2))["device"]
            return "samsung", i.get("name") or "Samsung"
        if port in (3000, 3001):
            WS(f"{'wss' if port == 3001 else 'ws'}://{ip}:{port}/", 2).close()
            return "lg", "Télé LG"
        if port == 6466:
            return "android", "Android TV"
        if port == 8080:
            r = json.loads(http(f"http://{ip}:8080/remoteControl/cmd?operation=10", timeout=2))["result"]
            return "orange", (r.get("data") or {}).get("friendlyName") or "Décodeur Orange"
        if port == 1925:
            for v in (6, 5, 1):
                try:
                    return "philips", json.loads(http(f"http://{ip}:1925/{v}/system", timeout=2)).get("name") or "Télé Philips"
                except urllib.error.HTTPError:
                    pass
        if port == 8060:
            x = http(f"http://{ip}:8060/query/device-info", timeout=2)
            m = re.search(r"<user-device-name>([^<]+)", x)
            if "<device-info" in x:
                return "roku", m.group(1) if m else "Roku"
        if port == 80:
            q = {"method": "getInterfaceInformation", "id": 1, "params": [], "version": "1.0"}
            r = json.loads(http(f"http://{ip}/sony/system", json.dumps(q).encode(),
                                {"Content-Type": "application/json"}, 2))["result"][0]
            return "sony", "Sony " + r.get("modelName", "Bravia")
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        pass
    return None


def do_scan(_):
    me = my_ip()
    if me == "127.0.0.1" or not ipaddress.ip_address(me).is_private:
        raise Erreur("Pas de Wi-Fi. Connecte-toi au même Wi-Fi que l'écran.")
    hosts = [str(h) for h in ipaddress.ip_network(me + "/24", strict=False).hosts() if str(h) != me]
    jobs = [(h, p) for h in hosts for p in (8001, 3001, 3000, 6466, 8080, 1925, 8060, 80)]

    def one(j):
        return (j[0], identify(*j)) if is_open(*j) else None
    found = {}
    with cf.ThreadPoolExecutor(100) as ex:
        for r in ex.map(one, jobs):
            if r and r[1]:
                ip, (t, name) = r
                found.setdefault((t, ip), str(name)[:40])
    have = {d["id"] for d in devices}
    return {"found": [{"type": t, "ip": ip, "name": n, "label": PILOTES[t].label}
                      for (t, ip), n in found.items() if f"{t}-{ip}" not in have]}


# ---------------------------------------------------------------- serveur
class Web(BaseHTTPRequestHandler):
    timeout = 60

    def log_message(self, *a):
        pass

    def out(self, code, body, ctype="application/json"):
        b = body.encode() if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(b)

    def host_ok(self):
        # Empêche un site web extérieur de se faire passer pour ce programme.
        h = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        if h == "localhost" or h.endswith(".local") or h == socket.gethostname():
            return True
        try:
            return ipaddress.IPv4Address(h).is_private
        except ValueError:
            return False

    def do_GET(self):
        if not self.host_ok():
            return self.out(403, {})
        p = self.path.split("?")[0]
        if p == "/":
            return self.out(200, PAGE, "text/html")
        if p == "/api/state":
            with glock:
                return self.out(200, {"devices": [public(d) for d in devices],
                                      "types": {k: v.label for k, v in PILOTES.items()}})
        self.out(404, {})

    def do_POST(self):
        fn = {"/api/scan": do_scan, "/api/pair": do_pair, "/api/send": do_send, "/api/remove": do_remove}.get(self.path)
        if not self.host_ok() or self.headers.get("X-Remote") != "1":
            return self.out(403, {})
        if not fn:
            return self.out(404, {})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 <= n <= 5000:
                return self.out(413, {})
            b = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(b, dict):
                raise ValueError
        except ValueError:
            return self.out(400, {})
        try:
            self.out(200, fn(b))
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            if not isinstance(e, (Erreur, OSError, TimeoutError, cf.TimeoutError)):
                print("Erreur :", repr(e))
            self.out(502, {"error": explain(e), "detail": detail(e, b) if self.path != "/api/scan" else ""})


class Serveur(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass


def show():
    # Navigateur intégré d'a-Shell : l'app reste au premier plan, donc active.
    os.system(f"internalbrowser http://127.0.0.1:{PORT}/")


def main():
    load()
    first = True
    while True:
        try:
            srv = Serveur(("127.0.0.1" if IPHONE else "0.0.0.0", PORT), Web)
        except OSError:
            if first and IPHONE:
                return show()
            if first:
                sys.exit(f"Le port {PORT} est déjà pris : le programme tourne peut-être déjà.")
            time.sleep(1)
            continue
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        if first:
            first = False
            if IPHONE:
                print("Télécommande lancée. Si elle ne s'affiche pas, touche : http://127.0.0.1:%d/" % PORT, flush=True)
                show()
            else:
                print(f"\n  Télécommande prête. Sur ton téléphone, même Wi-Fi : http://{my_ip()}:{PORT}\n"
                      "  Laisse cette fenêtre ouverte. Ctrl+C pour arrêter.\n", flush=True)
        # iOS ferme parfois le serveur pendant la veille : on le relance.
        while is_open("127.0.0.1", PORT, 2) or is_open("127.0.0.1", PORT, 2):
            time.sleep(1.5)
        threading.Thread(target=srv.shutdown, daemon=True).start()
        srv.server_close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
