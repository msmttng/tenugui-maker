# -*- coding: utf-8 -*-
"""
仲羽田（江戸角字）＆ 大小あられ 配置アプリのビルド。
app_template.html の /*__LIB__*/ に arare_shapes.json の粒形状を、
/*__EMBLEM__*/ に emblem_vector.json の丸紋「仲はねだ」ベクター輪郭を埋め込み、2種類のHTMLを作る。

  arare_app.html             … 単体で動く版（ダブルクリックでブラウザが開く。保存は通常のダウンロード）
  arare_app_artifact.html    … アーティファクト公開用

使い方:  python build_app.py
文字コード: すべて UTF-8 で読み書きする
"""
import datetime
import json
import re
from pathlib import Path

here = Path(__file__).resolve().parent
tpl = (here / "app_template.html").read_text(encoding="utf-8")
shapes = json.loads((here / "arare_shapes.json").read_text(encoding="utf-8"))["shapes"]
lib_js = "const LIB=" + json.dumps(shapes, separators=(",", ":")) + ";"

emblem_path = here / "emblem_vector.json"
if emblem_path.exists():
    emblem_data = json.loads(emblem_path.read_text(encoding="utf-8"))
    emblem_js = "const EMBLEM=" + json.dumps(emblem_data, separators=(",", ":")) + ";"
else:
    emblem_js = "const EMBLEM={loops:[]};"

hanten_logo_path = here / "hanten_logo_b64.txt"
if hanten_logo_path.exists():
    hanten_b64 = hanten_logo_path.read_text(encoding="utf-8").strip()
    hanten_js = f'const HANTEN_LOGO_B64="{hanten_b64}";'
else:
    hanten_js = 'const HANTEN_LOGO_B64="";'

fuda_svg_path = here / "fuda_logo_teal.svg"
if fuda_svg_path.exists():
    svg_txt = fuda_svg_path.read_text(encoding="utf-8")
    m = re.search(r'\bd="([^"]+)"', svg_txt)
    fuda_d = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    vb = re.search(r'viewBox="([^"]+)"', svg_txt)
    fuda_vb = vb.group(1).strip() if vb else "0 0 538 566.93"
    fuda_js = "const FUDA_LOGO_PATH_D=" + json.dumps(fuda_d) + ";const FUDA_LOGO_VIEWBOX=" + json.dumps(fuda_vb) + ";"
else:
    fuda_js = 'const FUDA_LOGO_PATH_D="";const FUDA_LOGO_VIEWBOX="0 0 538 566.93";'

# 札ベース（部品分解・彫刻筆文字用）。配置用の札ロゴ（fuda_logo_teal.svg）とは別のファイル
base_svg_path = here / "fuda_base_parts.svg"
if base_svg_path.exists():
    btxt = base_svg_path.read_text(encoding="utf-8")
    bm = re.search(r'\bd="([^"]+)"', btxt)
    base_d = re.sub(r"\s+", " ", bm.group(1)).strip() if bm else ""
    fuda_js += "const FUDA_BASE_PATH_D=" + json.dumps(base_d) + ";"

# 札ロゴの中の文字を差し替える書体データ（fuda_fonts_build.py で作る。6文字ぶんの輪郭だけ）
fonts_path = here / "fuda_fonts.json"
if fonts_path.exists():
    fuda_js += "const FUDA_FONT_DATA=" + fonts_path.read_text(encoding="utf-8").strip() + ";"
else:
    fuda_js += "const FUDA_FONT_DATA=null;"

body = (
    tpl.replace("/*__LIB__*/", lib_js)
    .replace("/*__EMBLEM__*/", emblem_js)
    .replace("/*__HANTEN_LOGO__*/", hanten_js)
    .replace("/*__FUDA_LOGO__*/", fuda_js)
    # 画面の版表示の横に出す、組み立てた日時（日本時間）。古い控えを見ていないかを確かめるため
    .replace("/*__BUILD_STAMP__*/", (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).strftime("%m/%d %H:%M"))
)

(here / "arare_app_artifact.html").write_text(body, encoding="utf-8")

standalone = (
    '<!doctype html>\n<html lang="ja">\n<head>\n<meta charset="utf-8">\n'
    '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
    "<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}"
    "body{margin:0}[hidden]{display:none!important}</style>\n</head>\n<body>\n"
    + body + "\n</body>\n</html>\n"
)
(here / "arare_app.html").write_text(standalone, encoding="utf-8")
print("built: arare_app.html, arare_app_artifact.html")
