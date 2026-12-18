# 少なく持って、深く進む

寝坊ロケットのブログです。公開URL: https://nebourocket.github.io/nebourocket_blog/

記事はMarkdownファイル1つで書けます。HTMLを手で触る必要はありません。
`main` ブランチにpushすると、GitHub Actionsが自動でビルドしてGitHub Pagesに公開します。

## 記事の書き方（3ステップ）

### 1. `posts/` にMarkdownファイルを作る

ファイル名は英小文字とハイフンで、記事の内容が分かるものにします（URLになります）。

例: `posts/minimal-desk.md`

GitHubのWeb画面でも作れます: リポジトリの `posts` フォルダ → 「Add file」→「Create new file」。

### 2. frontmatterと本文を書く

`posts/_template.md` をコピーして使うのが簡単です。

```markdown
---
title: 記事のタイトル
chapter: 暮らしを整える
date: 2026-12-18
description: 検索結果やSNSで表示される、記事の短い説明文です。
---

ここから本文を書きます。段落は空行で分けます。

## 見出し

- 箇条書きも使えます
- **太字**や[リンク](https://note.com/nebourocket)も使えます
```

- `chapter` は次の4つのどれか: `暮らしを整える` / `体を整える` / `研究と書くこと` / `作ること`
- 番号（001, 002, ...）と読了時間は自動で付きます。日付順に番号が振られます
- `description` は省略できます（省略時は本文の冒頭が使われます）

### 3. pushする（またはWeb画面でコミットする）

`main` に入った時点で自動公開されます。数分後に https://nebourocket.github.io/nebourocket_blog/ に反映されます。
トップの章立て一覧・sitemap.xml・RSSも自動で更新されます。

## ローカルプレビュー

```bash
python3 build.py && python3 -m http.server -d _site 8000
```

ブラウザで http://localhost:8000 を開いてください（`build.py` はPython標準ライブラリだけで動きます）。

## 構成

- `posts/*.md` … 記事（`_` で始まるファイルはテンプレートで、公開されません）
- `about.md` … 「このブログについて」ページ
- `build.py` … サイト生成スクリプト
- `assets/style.css` … スタイル
- `_site/` … 生成物（Git管理外）
- `.github/workflows/deploy.yml` … mainへのpushで自動公開

## メモ

- 外部スクリプト・外部フォント・解析タグは入れていません。読者のデータは外部に送信されません
- コメント欄や投稿フォームはありません。書き込めるのはリポジトリ所有者だけです
