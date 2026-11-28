#!/usr/bin/env python3
"""Web版の genzaichi_map.html から、アプリ版の www/index.html を作る。
使い方: python3 scripts/make_native.py genzaichi_map.html www/index.html
"""
import re, sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n < 1:
        sys.exit(f'見つかりません: {old[:70]!r}')
    s = s.replace(old, new, count if count else n)

# 1. 地図ライブラリをアプリ内に同梱したものに切り替え
s = re.sub(r'https://unpkg\.com/maplibre-gl@[\d.]+/dist/', 'lib/', s)
# Capacitor のコア（プラグインの呼び出しに必要）を地図ライブラリより前に読み込む
rep('<script src="lib/maplibre-gl.js"></script>', '<script src="lib/capacitor.js"></script>\n<script src="lib/maplibre-gl.js"></script>')

# 2. ネイティブ判定・IndexedDB版の保存庫（WebViewのCache APIの代わり）
NATIVE_HEAD = r"""
const NATIVE = !!(window.Capacitor && window.Capacitor.isNativePlatform && window.Capacitor.isNativePlatform());
const PLATFORM = NATIVE ? window.Capacitor.getPlatform() : 'web';
const _plugins = {};
const plugin = n => NATIVE ? (_plugins[n] || (_plugins[n] = window.Capacitor.registerPlugin(n))) : null;
// Cache API と同じ使い方ができる IndexedDB 版（アプリ内で確実に地図を保存するため）
const idbCaches = (() => {
  let dbp = null;
  const db = () => dbp || (dbp = new Promise((res, rej) => {
    const r = indexedDB.open('hakuchizu-store', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('kv');
    r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
  }));
  const tx = async (mode, fn) => { const d = await db(); return new Promise((res, rej) => {
    const t = d.transaction('kv', mode); const st = t.objectStore('kv'); const out = fn(st);
    t.oncomplete = () => res(out && out.result !== undefined ? out.result : undefined); t.onerror = () => rej(t.error); }); };
  const open = async (name) => ({
    async match(url) { const v = await tx('readonly', st => st.get(name + '|' + url)); return v ? new Response(v) : undefined; },
    async put(url, resp) { const b = await resp.arrayBuffer(); await tx('readwrite', st => st.put(b, name + '|' + url)); }
  });
  const del = async (name) => {
    const d = await db();
    await new Promise((res, rej) => { const t = d.transaction('kv', 'readwrite'); const st = t.objectStore('kv');
      const range = IDBKeyRange.bound(name + '|', name + '|￿'); st.delete(range); t.oncomplete = res; t.onerror = () => rej(t.error); });
    return true;
  };
  return { open, delete: del };
})();
const CACHES = NATIVE ? idbCaches : window.caches;
"""
rep("const $ = id => document.getElementById(id);", "const $ = id => document.getElementById(id);" + NATIVE_HEAD)
rep("const hasCache = 'caches' in window;", "const hasCache = NATIVE || 'caches' in window;")
# script内の caches. を CACHES. に（window.caches の定義行は除く）
head, body = s.split('const CACHES = NATIVE', 1)
body = re.sub(r'(?<![\w.])caches\.', 'CACHES.', body)
s = head + 'const CACHES = NATIVE' + body

# 3. Service Worker はアプリでは不要
rep("if ('serviceWorker' in navigator) navigator.serviceWorker.register('./sw.js')",
    "if (!NATIVE && 'serviceWorker' in navigator) navigator.serviceWorker.register('./sw.js')")

# 4. 位置情報：アプリでは画面を消しても続く BackgroundGeolocation を使う
m = re.search(r"navigator\.geolocation\.watchPosition\(onPos, onErr, \{[^}]*\}\);", s)
if not m: sys.exit('watchPosition が見つかりません')
s = s.replace(m.group(0), "startWatch();")
WATCH = r"""
// ---------- 位置の取得（アプリ版は画面を消しても記録を続ける） ----------
let bgWatcherId = null;
async function startWatch() {
  if (!NATIVE) { navigator.geolocation.watchPosition(onPos, onErr, { enableHighAccuracy: true, maximumAge: 1000, timeout: 20000 }); return; }
  const useWeb = (why) => {
    msg('通常の位置情報で取得します（画面を消すと記録が止まります）：' + why);
    navigator.geolocation.watchPosition(onPos, onErr, { enableHighAccuracy: true, maximumAge: 1000, timeout: 20000 });
  };
  if (!window.Capacitor.isPluginAvailable || !window.Capacitor.isPluginAvailable('BackgroundGeolocation')) { useWeb('背景記録の部品が見つかりません'); return; }
  const BG = plugin('BackgroundGeolocation');
  if (PLATFORM === 'android') { try { const LN = plugin('LocalNotifications'); if (LN) await LN.requestPermissions(); } catch (e) {} }
  msg('位置情報を開始しています…（許可を求められたら「許可」を選んでください）');
  let gotFirst = false;
  setTimeout(() => { if (!gotFirst) msg('まだ位置が取れていません。空が見える場所で少し待つか、設定アプリ → 白地図ナビ → 位置情報 が「常に」か「使用中のみ」になっているか確認してください。'); }, 20000);
  try {
    bgWatcherId = await BG.addWatcher({
      backgroundTitle: '白地図ナビ',
      backgroundMessage: '走行記録のため位置情報を使用しています',
      requestPermissions: true, stale: false, distanceFilter: 3
    }, (loc, err) => {
      if (err) {
        if (err.code === 'NOT_AUTHORIZED') { msg('位置情報が許可されていません。設定アプリでこのアプリの位置情報を「常に」または「使用中のみ」にしてください。'); try { BG.openSettings(); } catch (e) {} }
        else msg('位置を取得できません：' + (err.message || err.code));
        return;
      }
      if (!loc) return;
      if (!gotFirst) { gotFirst = true; msg(''); }
      onPos({ timestamp: loc.time || Date.now(), coords: { longitude: loc.longitude, latitude: loc.latitude, accuracy: loc.accuracy,
        altitude: loc.altitude, speed: loc.speed, heading: loc.bearing } });
    });
    if (!gotFirst) msg('GPSの電波を待っています…');
  } catch (e) { useWeb(String(e && e.message || e)); }
}
"""
# startWatch の定義は onPos の直前に入れる
rep("function onPos(p) {", WATCH + "\nfunction onPos(p) {")

# 5. GPXの保存・共有：アプリでは共有シート（「ファイルに保存」も選べる）
NATIVE_TAIL = r"""
// ---------- アプリ版：GPXは共有シートで保存・送信 ----------
if (NATIVE) {
  const shareGpx = async () => {
    if (!track.length) return;
    try {
      const FS = plugin('Filesystem'), SH = plugin('Share');
      const name = gpxFileName();
      const w = await FS.writeFile({ path: name, data: buildGpx(), directory: 'CACHE', encoding: 'utf8' });
      await SH.share({ title: '走行記録', files: [w.uri] });
    } catch (e) { if (!String(e).includes('cancel')) $('tInfo').textContent = 'GPXを共有できませんでした：' + e; }
  };
  $('tGpx').onclick = shareGpx; $('tShare').onclick = shareGpx;
  $('tGpx').textContent = 'GPXを保存・共有';
  $('tShare').style.display = 'none';
  $('bWake').style.display = 'none';           // アプリ版は画面を消しても記録が続くので不要
}
"""
idx = s.rfind('}\n</script>')
if idx < 0: sys.exit('スクリプトの終わりが見つかりません')
s = s[:idx] + NATIVE_TAIL + s[idx:]

# 6. 説明文
s = s.replace('画面を消したり別のアプリに切り替えたりした間は、ブラウザの仕組み上、記録が止まります（再開すると別の区間として続きを記録します）。',
              'アプリ版は、画面を消したり別のアプリに切り替えたりしても記録を続けます。')
s = s.replace('「開始」を押して、位置情報の利用を「許可」してください。<br>',
              '「開始」を押して、位置情報の利用を「許可」してください。画面を消しても記録を続けるには「常に許可」を選んでください。<br>')

open(dst, 'w', encoding='utf-8').write(s)
print('作成しました:', dst)
