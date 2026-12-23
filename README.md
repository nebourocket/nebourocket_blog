# 南の島をめざすミニマリストエンジニアの波待ちブログ | 寝坊ロケット

寝坊ロケットのブログです。公開URL: https://nebourocket.is-a.dev/nebourocket_blog/

記事はMarkdownファイル1つで書けます。日付の新しい順に並びます。GitHub Pagesは生成済みの `docs/` を配信します。

## 記事の書き方（これだけ）

1. `posts/_template.md` をコピーし、`posts/` に新しい名前で置く。ファイル名は英小文字とハイフン（例: `posts/minimal-desk.md`）。これがURLになるので公開後も維持する。
2. `title` と本文を書く。`date` は実際の公開日（YYYY-MM-DD）、`tags` は検索テーマに合うものをカンマ区切りで記載する。
3. `BLOG_NO_TRANSLATE=1 python3 build.py` で生成し、記事と `docs/` を確認する。日本語から自動翻訳を行う場合は下記の手順を使う。
4. 変更をコミットしてGitHubに反映する。`docs/` はビルド生成物なので手作業で編集しない。

frontmatterは全部省略もできます。その場合は本文の最初の `# 見出し` がタイトル、日付はビルドした日として表示されます。検索用の公開日を正確に保つには、日付を明記してください。

```markdown
# 今日の海は静かだった

本文をここに書きます。
```

- `description`（検索結果・SNSでの説明文）は省略可。省略時は本文の冒頭が使われます。記事ごとに固有の説明を推奨。
- `updated` は記事内容の重要な改稿日。サイトマップと構造化データに使用するので、順位対策だけで日付を変えない。
- コードはMarkdownのコードフェンス、画像は `![説明](画像URL)` で記載できます。

## 英語版について

記事を日本語と英語の両方で書く必要はありません。日本語の記事と、その英語版を1つのURLで切り替えられるように生成します。

- `posts/<記事名>.en.md` を用意すれば手書きの英訳を優先します。
- `python3 build.py` はネット接続時に外部の翻訳APIで英訳を試み、結果を `translations/<記事名>.en.json` にキャッシュします。原文変更時は再翻訳します。非公開の文章・個人情報を自動翻訳に送らないでください。
- 外部翻訳に失敗した場合は英語表示も日本語のままになり、次のビルドで再試行します。
- `BLOG_NO_TRANSLATE=1 python3 build.py` はネット接続なしでビルドでき、自動翻訳の代わりに手書き英訳・キャッシュ・日本語を使用します。
- 読者は右上のEnglishボタンで日本語／英語を切り替えられます。

## ローカルプレビュー

```bash
BLOG_NO_TRANSLATE=1 python3 build.py
python3 -m http.server -d _site 8000
```

`build.py` はPython標準ライブラリだけで動き、`_site/` と `docs/`（GitHub Pages配信）を更新します。

## 構成

- `posts/*.md` … 記事（`_` で始まるファイルはテンプレート）
- `translations/*.en.json` … 自動英訳キャッシュ（自動生成）
- `about.md` / `about.en.md` … このブログについて（日本語／英語）
- `build.py` … サイト生成スクリプト
- `seo.py` … canonical、構造化データ、SNSメタ情報、サイトマップ生成
- `assets/style.css` … レスポンシブなダークテーマ
- `tests/` … ビルド・Markdown・SEO検証
- `SEO-AUDIT.md` … SEO運用と検索状況の確認方法
- `docs/` … 生成物（GitHub Pages配信）

## 検証

```bash
python3 -m unittest discover -s tests -v
BLOG_NO_TRANSLATE=1 python3 build.py
```

インデックス状況・検索順位はGoogle Search Consoleで確認します。技術的なSEO設定だけで上位表示は保証されません。

## メモ

- 外部スクリプト・外部フォント・解析タグは入れていません。読者のデータを自動的に外部へ送信しません。
- コメント欄や投稿フォームはありません。
