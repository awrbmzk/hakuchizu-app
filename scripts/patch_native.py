#!/usr/bin/env python3
"""npx cap add の後に、位置情報（バックグラウンド記録）のための設定を書き足す。
使い方: python3 scripts/patch_native.py ios   /   python3 scripts/patch_native.py android
"""
import plistlib, re, sys
from pathlib import Path

target = sys.argv[1]

if target == 'ios':
    p = Path('ios/App/App/Info.plist')
    d = plistlib.loads(p.read_bytes())
    d['NSLocationWhenInUseUsageDescription'] = '地図に現在地を表示し、走行記録を残すために位置情報を使います。'
    d['NSLocationAlwaysAndWhenInUseUsageDescription'] = '画面を消している間も走行記録を続けるために位置情報を使います。'
    d['NSLocationAlwaysUsageDescription'] = '画面を消している間も走行記録を続けるために位置情報を使います。'
    modes = d.get('UIBackgroundModes', [])
    if 'location' not in modes:
        modes.append('location')
    d['UIBackgroundModes'] = modes
    d['UIFileSharingEnabled'] = True            # 「ファイル」アプリから見えるように
    d['LSSupportsOpeningDocumentsInPlace'] = True
    p.write_bytes(plistlib.dumps(d))
    print('Info.plist を更新しました')

elif target == 'android':
    p = Path('android/app/src/main/res/values/strings.xml')
    s = p.read_text(encoding='utf-8')
    if 'capacitor_background_geolocation_notification_channel_name' not in s:
        s = s.replace('</resources>',
            '    <string name="capacitor_background_geolocation_notification_channel_name">走行記録</string>\n</resources>')
    p.write_text(s, encoding='utf-8')
    print('strings.xml を更新しました')

else:
    sys.exit('ios か android を指定してください')
