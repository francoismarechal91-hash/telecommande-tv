/*
  TÉLÉCOMMANDE TV - relais Wi-Fi vers infrarouge pour ESP32 (DevKit classique)

  1. Remplis les deux lignes WIFI ci-dessous.
  2. Branche :
       émetteur IR  : signal -> GPIO 4,  VCC -> 5V (VIN),  GND -> GND
       récepteur IR : signal -> GPIO 27, VCC -> 3V3 (jamais 5V),  GND -> GND
  3. Arduino IDE : carte "ESP32 Dev Module", puis Téléverser.
  4. Sur le téléphone, même Wi-Fi : http://telecommande.local
     (ou l'adresse IP affichée dans le moniteur série, 115200 bauds)

  Aucune bibliothèque à installer en plus du support ESP32.
  Si le Wi-Fi est introuvable, le boîtier crée son propre réseau :
  "Telecommande-TV", mot de passe "telecommande", page http://192.168.4.1
*/
#include <WiFi.h>
#include <WebServer.h>
#include <ESPmDNS.h>
#include <LittleFS.h>

const char* WIFI_NOM = "NOM_DE_TON_WIFI";      // réseau 2,4 GHz
const char* WIFI_MDP = "MOT_DE_PASSE_WIFI";

const int PIN_TX = 4;
const int PIN_RX = 27;

const int MAX_EDGES = 300;
const uint32_t FRAME_GAP_US = 20000;   // silence qui termine une trame

const char PAGE[] PROGMEM = R"HTMLPAGE(<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<meta name="apple-mobile-web-app-title" content="Télécommande">
<meta name="theme-color" content="#101214">
<title>Télécommande TV</title>
<style>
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
body:not(.learn) [data-k].no{opacity:.42}
body.learn [data-k]:not(.no){box-shadow:inset 0 0 0 2px var(--a)}
body.learn #gear{background:var(--a);color:#1b1404}
body.learn #fav{display:none}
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
<button id="gear" aria-label="Réglages et apprentissage"><svg viewBox="0 0 24 24"><path d="M4 7h9M19 7h1M4 17h1M11 17h9"/><circle cx="16" cy="7" r="2.6"/><circle cx="8" cy="17" r="2.6"/></svg></button>
</header>
<section id="set">
<p>Touche un bouton ci-dessous, puis suis les indications avec ta vraie télécommande. Les boutons entourés sont déjà appris.</p>
<label>Fréquence infrarouge<select id="fq"><option value="36">36 kHz</option><option value="38">38 kHz</option><option value="40">40 kHz</option><option value="56">56 kHz</option></select></label>
<label>Envois par appui<select id="rp"><option>1</option><option>2</option><option>3</option></select></label>
<p style="margin:18px 0 0">Chaînes favorites</p><div id="fl"></div>
<div class="row" style="grid-template-columns:1fr 1fr"><button id="add">Ajouter</button><button id="save">Enregistrer</button></div>
</section>
<div id="fav"></div>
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
<dialog id="dlg"><h2 id="dt"></h2><p id="dp" role="status"></p><button id="dx">Fermer</button><button id="df">Oublier cette touche</button></dialog>
<script>
var DEMO=false;
var $=function(i){return document.getElementById(i)},S={learned:[],freq:38,rep:1,favs:[]},run=0;
var DEF=[["TF1","1"],["France 2","2"],["France 3","3"],["France 5","5"],["M6","6"]];
var wait=function(ms){return new Promise(function(r){setTimeout(r,ms)})};
"1234567890".split("").forEach(function(n){var b=document.createElement("button");b.dataset.k="n"+n;b.textContent=n;if(n=="0")b.style.gridColumn=2;$("num").append(b)});
function msg(t,e){$("st").textContent=t;$("st").className=e?"err":""}
async function api(p,body){
  if(DEMO)return demo(p,body);
  var get=body===undefined,c=new AbortController(),t=setTimeout(function(){c.abort()},4000);
  try{var r=await fetch("/api/"+p,{method:get?"GET":"POST",headers:{"X-Remote":"1","Content-Type":"text/plain"},body:get?undefined:body,signal:c.signal});
    if(!r.ok){var e=new Error("http");e.code=r.status;throw e}
    return await r.json()}finally{clearTimeout(t)}
}
var dl=0;
async function demo(p){await wait(40);
  if(p=="state")return{learned:[].map.call(document.querySelectorAll("[data-k]"),function(b){return b.dataset.k}),freq:38,rep:1,favs:[]};
  if(p.indexOf("learn?")==0){dl=Date.now();return{}}
  if(p=="learn")return{st:Date.now()-dl>1200?"ok":"wait"};
  return{}}
function name(k){var b=document.querySelector('[data-k="'+k+'"]');return b.getAttribute("aria-label")||b.textContent}
function paint(){document.querySelectorAll("[data-k]").forEach(function(b){b.classList.toggle("no",S.learned.indexOf(b.dataset.k)<0)});
  $("fq").value=S.freq;$("rp").value=S.rep;$("fav").textContent="";
  S.favs.forEach(function(f){var b=document.createElement("button");b.textContent=f[0];b.onclick=function(){zap(f)};$("fav").append(b)})}
function idle(){msg(DEMO?"Aperçu, sans décodeur":S.learned.length?"Prête":"Aucune touche apprise. Ouvre les réglages en haut à droite.")}
async function load(){try{S=await api("state");if(!S.favs||!S.favs.length)S.favs=DEF.slice();paint();idle()}catch(e){msg("Boîtier injoignable. Vérifie le Wi-Fi.",1)}}
async function send(k){
  if(S.learned.indexOf(k)<0){msg("« "+name(k)+" » n'est pas encore apprise",1);return false}
  try{await api("send?k="+k,"");msg(name(k));if(navigator.vibrate)navigator.vibrate(12);return true}
  catch(e){msg(e.code?"Envoi refusé par le boîtier":"Boîtier injoignable. Vérifie le Wi-Fi.",1);return false}}
var zapping=false;
async function zap(f){if(zapping)return;zapping=true;
  try{for(var d of f[1]){if(!await send("n"+d))return;await wait(300)}msg(f[0])}finally{zapping=false}}
/* appui long = répétition */
var held=null;
document.querySelectorAll("[data-k]").forEach(function(b){var k=b.dataset.k,ptr=0;
  b.addEventListener("contextmenu",function(e){e.preventDefault()});
  if(b.hasAttribute("data-h")){
    b.addEventListener("pointerdown",async function(){if(document.body.classList.contains("learn"))return;ptr=1;var me=held={};
      if(!await send(k))return;await wait(350);while(held===me){if(!await send(k))break;await wait(120)}});
    ["pointerup","pointercancel","pointerleave"].forEach(function(n){b.addEventListener(n,function(){held=null})})}
  b.addEventListener("click",function(){if(document.body.classList.contains("learn"))return learn(k);
    if(ptr){ptr=0;return}send(k)})});
addEventListener("blur",function(){held=null});
async function one(k,v,me){await api("learn?k="+k+"&v="+v,"");
  for(;;){await wait(250);if(run!==me)return"stop";var r=await api("learn");if(r.st!="wait")return r.st}}
async function learn(k){var me=++run;$("dt").textContent=name(k);$("dx").textContent="Annuler";$("df").hidden=S.learned.indexOf(k)<0;
  $("df").onclick=async function(){run++;try{await api("forget?k="+k,"");S.learned=S.learned.filter(function(x){return x!=k});paint();$("dlg").close()}catch(e){$("dp").textContent="Boîtier injoignable."}};
  $("dp").textContent="Vise le récepteur à 5 cm et appuie brièvement sur la touche de ta vraie télécommande.";
  if(!$("dlg").open)$("dlg").showModal();
  try{var r=await one(k,0,me);if(r=="stop")return;
    if(r=="ok"){if(S.learned.indexOf(k)<0)S.learned.push(k);paint();
      $("dp").textContent="Bien reçu. Relâche, puis appuie une deuxième fois sur la même touche.";
      r=await one(k,1,me);if(r=="stop")return}
    $("dp").textContent=r=="ok"?"Touche apprise.":r=="full"?"Impossible d'enregistrer la touche.":"Aucun signal reçu. Vérifie que ta télécommande est en mode infrarouge.";
  }catch(e){if(run!==me)return;$("dp").textContent="Boîtier injoignable. Vérifie le Wi-Fi."}
  $("dx").textContent="Fermer"}
$("dx").onclick=function(){$("dlg").close()};
$("dlg").addEventListener("close",function(){run++});
$("gear").onclick=function(){var on=document.body.classList.toggle("learn");if(on){msg("Réglages");rows()}else{idle()}};
async function cfg(){try{await api("cfg?f="+$("fq").value+"&r="+$("rp").value,"");S.freq=+$("fq").value;S.rep=+$("rp").value;msg("Réglage enregistré")}catch(e){msg("Réglage non enregistré",1)}}
$("fq").onchange=$("rp").onchange=cfg;
function row(f){var d=document.createElement("div");d.className="f";
  var a=document.createElement("input"),n=document.createElement("input"),x=document.createElement("button");
  a.value=f[0];a.maxLength=20;a.placeholder="Nom";a.setAttribute("aria-label","Nom de la chaîne");
  n.value=f[1];n.maxLength=4;n.inputMode="numeric";n.placeholder="N°";n.setAttribute("aria-label","Numéro de la chaîne");
  x.textContent="×";x.setAttribute("aria-label","Supprimer");x.onclick=function(){d.remove()};d.append(a,n,x);$("fl").append(d)}
function rows(){$("fl").textContent="";S.favs.forEach(row)}
$("add").onclick=function(){if($("fl").children.length<20)row(["",""])};
$("save").onclick=async function(){var l=[].map.call($("fl").children,function(d){var i=d.querySelectorAll("input");return[i[0].value.trim(),i[1].value.replace(/\D/g,"")]}).filter(function(f){return f[0]&&f[1]});
  try{await api("favs",JSON.stringify(l));S.favs=l;paint();msg("Favoris enregistrés")}catch(e){msg("Favoris non enregistrés",1)}};
document.addEventListener("visibilitychange",function(){if(!document.hidden&&!document.body.classList.contains("learn"))load()});
load();
</script></body></html>
)HTMLPAGE";

WebServer server(80);
int freqKHz = 38, repeats = 1;

// ---------- Réception (apprentissage) ----------
enum LearnState { L_IDLE, L_ARMING, L_WAIT, L_OK, L_TIMEOUT, L_FULL };
volatile LearnState learnState = L_IDLE;
volatile uint32_t edges[MAX_EDGES];
volatile int edgeCount = 0;
volatile uint32_t lastEdge = 0;
String learnKey;
int learnVariant = 0;
uint32_t learnStart = 0;

void IRAM_ATTR onEdge() {
  uint32_t now = micros();
  if (learnState == L_WAIT && edgeCount < MAX_EDGES) {
    bool afterGap = edgeCount > 0 && now - lastEdge > FRAME_GAP_US;
    if (!afterGap) { edges[edgeCount] = now; edgeCount = edgeCount + 1; }
    else return;                       // trame finie : loop() va la traiter
  }
  lastEdge = now;
}

String keyPath(const String& k, int v) { return "/k_" + k + (v ? "_b" : "_a"); }

int readFrame(const String& path, uint16_t* out) {
  if (!LittleFS.exists(path)) return 0;
  File f = LittleFS.open(path, "r");
  if (!f) return 0;
  int n = f.read((uint8_t*)out, MAX_EDGES * 2) / 2;
  f.close();
  return n;
}

bool writeFrame(const String& path, const uint16_t* d, int n) {
  File f = LittleFS.open(path, "w");
  if (!f) return false;
  bool ok = f.write((const uint8_t*)d, n * 2) == (size_t)(n * 2);
  f.close();
  return ok;
}

void removeFile(const String& p) { if (LittleFS.exists(p)) LittleFS.remove(p); }

bool sameFrame(const uint16_t* a, int na, const uint16_t* b, int nb) {
  if (na != nb) return false;
  for (int i = 0; i < na; i++)
    if (abs((int)a[i] - (int)b[i]) > 150 + a[i] / 5) return false;
  return true;
}

void handleLearning() {
  if (learnState != L_ARMING && learnState != L_WAIT) return;
  noInterrupts();
  uint32_t quiet = micros() - lastEdge;
  int n = edgeCount;
  interrupts();

  if (millis() - learnStart > 15000) { learnState = L_TIMEOUT; return; }
  if (learnState == L_ARMING) {        // attendre que la touche soit relâchée
    if (quiet > 400000) { edgeCount = 0; learnState = L_WAIT; }
    return;
  }
  if (n == 0 || quiet < FRAME_GAP_US) return;
  if (n < 16) { edgeCount = 0; return; }   // parasite

  static uint16_t d[MAX_EDGES], a[MAX_EDGES];
  int len = n - 1;
  if (len % 2 == 0) len--;             // une trame finit par une impulsion
  for (int i = 0; i < len; i++) d[i] = (uint16_t)(edges[i + 1] - edges[i]);

  bool ok = true;
  if (learnVariant == 0) {
    ok = writeFrame(keyPath(learnKey, 0), d, len);
    removeFile(keyPath(learnKey, 1));
  } else {
    // Certains codes alternent à chaque appui : on garde alors les deux.
    int na = readFrame(keyPath(learnKey, 0), a);
    if (!sameFrame(a, na, d, len)) ok = writeFrame(keyPath(learnKey, 1), d, len);
  }
  learnState = ok ? L_OK : L_FULL;
}

// ---------- Émission ----------
#if ESP_ARDUINO_VERSION_MAJOR >= 3
void carrierSetup() { ledcAttach(PIN_TX, freqKHz * 1000, 8); ledcWrite(PIN_TX, 0); }
void carrierFreq()  { ledcChangeFrequency(PIN_TX, freqKHz * 1000, 8); ledcWrite(PIN_TX, 0); }
inline void carrier(bool on) { ledcWrite(PIN_TX, on ? 85 : 0); }
#else
void carrierSetup() { ledcSetup(0, freqKHz * 1000, 8); ledcAttachPin(PIN_TX, 0); ledcWrite(0, 0); }
void carrierFreq()  { ledcSetup(0, freqKHz * 1000, 8); ledcWrite(0, 0); }
inline void carrier(bool on) { ledcWrite(0, on ? 85 : 0); }
#endif

void sendFrame(const uint16_t* d, int n) {
  uint32_t t = micros();
  for (int i = 0; i < n; i++) {
    carrier(i % 2 == 0);
    t += d[i];
    while ((int32_t)(t - micros()) > 0) {}
  }
  carrier(false);
}

bool sendKey(const String& k) {
  static bool toggle = false;
  static uint16_t d[MAX_EDGES];
  int n = 0;
  toggle = !toggle;
  if (toggle) n = readFrame(keyPath(k, 1), d);
  if (n == 0) n = readFrame(keyPath(k, 0), d);
  if (n == 0) return false;
  for (int r = 0; r < repeats; r++) {
    if (r) delay(45);
    sendFrame(d, n);
  }
  return true;
}

// ---------- Serveur ----------
void json(int code, const String& s) {
  server.sendHeader("Cache-Control", "no-store");
  server.send(code, "application/json", s);
}

// Bloque les requêtes venant d'autres sites web ouverts sur le téléphone.
bool allowed() {
  if (server.header("X-Remote") == "1") return true;
  json(403, "{}");
  return false;
}

bool getKey(String& k) {
  k = server.arg("k");
  bool ok = k.length() > 0 && k.length() <= 12;
  for (unsigned i = 0; ok && i < k.length(); i++) ok = isAlphaNumeric(k[i]);
  if (!ok) json(400, "{}");
  return ok;
}

void saveConfig() {
  File f = LittleFS.open("/cfg", "w");
  if (f) { f.printf("%d %d", freqKHz, repeats); f.close(); }
}

void loadConfig() {
  if (!LittleFS.exists("/cfg")) return;
  File f = LittleFS.open("/cfg", "r");
  if (!f) return;
  int a = f.parseInt(), b = f.parseInt();
  f.close();
  if (a >= 30 && a <= 60) freqKHz = a;
  if (b >= 1 && b <= 3) repeats = b;
}

void apiState() {
  String s = "{\"learned\":[";
  bool first = true;
  File root = LittleFS.open("/");
  for (File f = root.openNextFile(); f; f = root.openNextFile()) {
    String n = f.name();
    if (n.startsWith("/")) n = n.substring(1);
    if (n.startsWith("k_") && n.endsWith("_a")) {
      if (!first) s += ",";
      first = false;
      s += "\"" + n.substring(2, n.length() - 2) + "\"";
    }
  }
  s += "],\"freq\":" + String(freqKHz) + ",\"rep\":" + String(repeats) + ",\"favs\":";
  String favs;
  if (LittleFS.exists("/favs")) {
    File f = LittleFS.open("/favs", "r");
    if (f) { favs = f.readString(); f.close(); }
  }
  s += (favs.length() ? favs : String("[]")) + "}";
  json(200, s);
}

void setupRoutes() {
  static const char* wanted[] = { "X-Remote" };
  server.collectHeaders(wanted, 1);
  server.on("/", HTTP_GET, []() { server.send_P(200, "text/html; charset=utf-8", PAGE); });
  server.on("/api/state", HTTP_GET, apiState);
  server.on("/api/send", HTTP_POST, []() {
    String k;
    if (!allowed() || !getKey(k)) return;
    json(sendKey(k) ? 200 : 404, "{}");
  });
  server.on("/api/learn", HTTP_POST, []() {
    String k;
    if (!allowed() || !getKey(k)) return;
    learnState = L_IDLE;
    learnKey = k;
    learnVariant = server.arg("v") == "1" ? 1 : 0;
    learnStart = millis();
    edgeCount = 0;
    learnState = L_ARMING;
    json(200, "{}");
  });
  server.on("/api/learn", HTTP_GET, []() {
    const char* s = learnState == L_OK ? "ok" : learnState == L_FULL ? "full"
                  : (learnState == L_ARMING || learnState == L_WAIT) ? "wait" : "timeout";
    json(200, String("{\"st\":\"") + s + "\"}");
  });
  server.on("/api/forget", HTTP_POST, []() {
    String k;
    if (!allowed() || !getKey(k)) return;
    learnState = L_IDLE;
    removeFile(keyPath(k, 0));
    removeFile(keyPath(k, 1));
    json(200, "{}");
  });
  server.on("/api/cfg", HTTP_POST, []() {
    if (!allowed()) return;
    int f = server.arg("f").toInt(), r = server.arg("r").toInt();
    if (f < 30 || f > 60 || r < 1 || r > 3) { json(400, "{}"); return; }
    freqKHz = f;
    repeats = r;
    carrierFreq();
    saveConfig();
    json(200, "{}");
  });
  server.on("/api/favs", HTTP_POST, []() {
    if (!allowed()) return;
    String b = server.arg("plain");
    if (b.length() > 3000 || !b.startsWith("[") || !b.endsWith("]")) { json(400, "{}"); return; }
    File f = LittleFS.open("/favs", "w");
    bool ok = f && f.print(b) == b.length();
    if (f) f.close();
    json(ok ? 200 : 500, "{}");
  });
  server.onNotFound([]() { json(404, "{}"); });
}

void setup() {
  Serial.begin(115200);
  if (!LittleFS.begin(true)) Serial.println("Erreur : mémoire interne inaccessible");
  loadConfig();
  carrierSetup();
  pinMode(PIN_RX, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_RX), onEdge, CHANGE);

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_NOM, WIFI_MDP);
  Serial.print("Connexion au Wi-Fi");
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) { delay(500); Serial.print("."); }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("\nOuvre http://telecommande.local ou http://");
    Serial.println(WiFi.localIP());
  } else {
    WiFi.disconnect();
    WiFi.mode(WIFI_AP);
    WiFi.softAP("Telecommande-TV", "telecommande");
    Serial.println("\nWi-Fi introuvable. Rejoins le réseau Telecommande-TV puis http://192.168.4.1");
  }
  if (MDNS.begin("telecommande")) MDNS.addService("http", "tcp", 80);
  setupRoutes();
  server.begin();
}

void loop() {
  server.handleClient();
  handleLearning();
  delay(1);
}
