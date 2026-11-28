# 白地図ナビ（アプリ版）

道路＋市町村界の白地図に現在地・走行記録・ナビを表示するアプリ。
Web版 `genzaichi_map.html` を Capacitor でスマホアプリにしたもので、アプリ版は画面を消しても走行記録を続けます。

## 中身
- `genzaichi_map.html` … Web版と同じ画面（ここを直せばアプリにも反映される）
- `scripts/make_native.py` … Web版からアプリ用の画面（www/index.html）を作る
- `scripts/patch_native.py` … 位置情報・バックグラウンド記録の設定を書き足す
- `.github/workflows/build.yml` … GitHub上で自動ビルド（iPhone用IPA・Android用APK）

## ビルド
ファイルを main ブランチに上げると自動でビルドされる。
Actions タブ → 「アプリをビルド」→ 最新の実行 → 下の Artifacts からダウンロード。
- `hakuchizu-navi-ios` … 署名なしIPA（Sideloadly などで自分のApple IDで署名してiPhoneに入れる。7日ごとに入れ直し）
- `hakuchizu-navi-android` … APK（そのままAndroidに入れられる）

出典：国土地理院ベクトルタイル／地理院タイル。ルート検索は OSRM デモサーバー、施設名検索は OpenStreetMap Nominatim（いずれも個人利用の範囲で）。
