# 少なく持って、深く進む

寝坊ロケットのブログです。公開URL: https://nebourocket.is-a.dev/nebourocket_blog/

記事はMarkdownファイル1つで書けます。章立てや番号は不要で、書いた順に日付で並びます。

## 記事の書き方（これだけ）

1. `posts/_template.md` をコピーして、`posts/` に新しい名前で置く
   （ファイル名は英小文字とハイフン。例: `posts/minimal-desk.md`。URLになります）
2. `title` と本文を書く。`date` は書いた日、`tags` は思いつくものでOK
3. Nebulaに「ブログ書いたよ」と声をかける（ビルドして公開に反映します）

frontmatterは全部省略もできます。その場合は本文の最初の `# 見出し` がタイトル、日付はビルドした日になります。最小形はこれだけです。

```markdown
# 今日の海は静かだった

本文をここに書きます。
```

- `tags` はカンマ区切りで自由に。タグページが自動でできます
- `description`（検索結果やSNSでの説明文）は省略可。省略時は本文の冒頭が使われます
- 画像は `![説明](画像URL)` で貼れます

## ローカルプレビュー

```bash
python3 build.py && python3 -m http.server -d _site 8000
```

`build.py` はPython標準ライブラリだけで動き、`_site/` と `docs/`（GitHub Pages配信）の両方を更新します。

## 構成

- `posts/*.md` … 記事（`_` で始まるファイルはテンプレートで、公開されません）
- `about.md` … 「このブログについて」ページ
- `build.py` … サイト生成スクリプト
- `assets/style.css` … スタイル（星空と海のテーマ）
- `docs/` … 生成物（GitHub Pagesはここを配信）

## メモ

- 外部スクリプト・外部フォント・解析タグは入れていません。読者のデータは外部に送信されません
- コメント欄や投稿フォームはありません
