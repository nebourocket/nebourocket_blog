# SEO運用と検証

公開URL: https://nebourocket.is-a.dev/nebourocket_blog/

検索上位を保証する仕組みはありません。まず検索エンジンが正しいページを発見し、記事の内容を把握できるようにし、読者の悩みを解決する独自の記事を積み重ねます。一般語「ブログ」は検索意図が広いため、エンジニアリング・ミニマリスト生活など具体的なテーマから伸ばします。

## 技術対策

- 各ページの絶対URLをcanonicalとサイトマップに出力。既存記事・タグ・aboutのURLを維持する。
- titleとdescriptionは記事のライターが固有に書く。ホームに主見出しを1つ置き、記事の通常のHTMLリンク・一覧・タグ・関連記事を維持する。
- WebSite、Blog、BlogPosting、ProfilePageのJSON-LDを生成。公開されている著者ページと実際の記事情報だけを構造化する。
- 実際の公開日をdate、重要な改稿日をupdatedとして任意にfrontmatterに記載する。ビルド日だけでlastmodを変更しない。
- SNSメタ情報（OGP、Twitter Cards）、ブランド共通のSNS画像、favicon。各記事の実画像がない場合は記事Schemaの画像にブランド共通画像を流用しない。
- 外部フォント・広告追跡スクリプトに依存しない軽量ページ。スマートフォンとキーボード操作に配慮する。
- 英語表示は同一ページの現在の切替方式。将来英語を独立して検索対象にする際には、人が確認した英訳に別URL・相互hreflang・自己canonicalを用意する。存在しない翻訳URLを登録しない。

## 公開後の確認

1. Google Search Consoleで現在のURLプレフィックス（末尾スラッシュを含む）の所有権を確認する。既存プロパティがあれば再登録しない。
2. https://nebourocket.is-a.dev/nebourocket_blog/sitemap.xml を提出する。
3. ホームと新しい記事にURL検査を行い、クロール可否、Googleが選ぶcanonical、インデックス状況を確認する。
4. PageSpeed Insightsでモバイル表示やLCP、INP、CLSを確認する。十分なアクセスがない場合、フィールドデータが得られない点に注意する。
5. 2〜4週間ごとに検索クエリ、表示回数、クリック数、平均掲載順位、CTRを確認する。インデックス状況やGoogle検索順位の実測はSearch Consoleで行う。

サイトはサブディレクトリで配信しているため、その配下のrobots.txtはホストルートの規則になりません。2026-12-23の確認ではホストルートのrobots.txtは404で、クロール禁止規則は確認されていません。サイトマップの提出にはSearch Consoleを使い、ルートを管理する権限がない場合に別サイトの設定を変更しないでください。

## 記事の方針

- 研究・データエンジニアリング・プログラミング：再現可能な手順、サンプルコード、公式資料、失敗する条件を明記する。
- ミニマリスト生活：実際に体験した工夫や持ち物整理など。予定や推測を実体験として書かない。
- 記事を読んだ人が次に知りたいことへ、自然な内部リンクでつなぐ。
- 読者に価値のない大量生成、無関係なキーワード、被リンク購入などを避ける。

## 参考資料

- [Google SEOスターターガイド](https://developers.google.com/search/docs/fundamentals/seo-starter-guide)
- [Google検索の基本事項](https://developers.google.com/search/docs/essentials)
- [サイトマップ](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)
- [構造化データ Article](https://developers.google.com/search/docs/appearance/structured-data/article)
- [多言語サイト](https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites)
- [robots.txtの解釈](https://developers.google.com/crawling/docs/robots-txt/robots-txt-spec)
- [ページエクスペリエンス](https://developers.google.com/search/docs/appearance/page-experience)
