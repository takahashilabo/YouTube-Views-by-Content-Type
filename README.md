# YouTube Views by Content Type

YouTube チャンネルの全動画を取得し、Shorts と通常動画に分類して再生回数を集計する Python スクリプトです。

- Shorts: 60 秒以下
- Long videos: 60 秒超

集計結果はターミナルに表示され、あわせて CSV ファイルにも出力されます。

## 機能

- チャンネルのアップロード済み動画を全件取得
- 動画時間から Shorts / Long を自動分類
- 各カテゴリの本数、合計再生回数、平均再生回数を表示
- 動画ごとのタイトル、再生回数、長さを一覧表示
- 結果をタイムスタンプ付き CSV として保存

## 動作環境

- Python 3.11 以上

依存パッケージ:

- google-api-python-client
- python-dotenv
- isodate

## セットアップ

### 1. 依存関係をインストール

このプロジェクトは [pyproject.toml](pyproject.toml) を使っています。

```bash
pip install -e .
```

または個別にインストールする場合:

```bash
pip install google-api-python-client python-dotenv isodate
```

### 2. YouTube Data API v3 を有効化

Google Cloud で YouTube Data API v3 を有効にし、API キーを作成してください。

### 3. .env ファイルを作成

プロジェクト直下に .env を作成します。

```env
YOUTUBE_API_KEY=your_api_key_here
CHANNEL_ID=UCxxxxxxxxxxxxxxxxxxxxxx
```

環境変数:

- YOUTUBE_API_KEY: 必須。YouTube Data API v3 の API キー
- CHANNEL_ID: 任意。対象チャンネルの ID

## 実行方法

```bash
python youtube_views.py
```

## 出力内容

実行すると、ターミナルに以下のような情報が表示されます。

- Channel ID
- Uploads playlist ID
- 総動画数
- Shorts / Long ごとの本数
- Shorts / Long ごとの合計再生回数
- Shorts / Long ごとの平均再生回数
- 各動画のタイトル、再生回数、再生時間
- 全カテゴリ合計の再生回数

さらに、実行ディレクトリに以下の形式で CSV が保存されます。

```text
youtube_views_YYYYMMDD_HHMMSS.csv
```

CSV の列:

- type
- title
- video_id
- views
- duration_iso

注意: 現在の実装では CSV の duration_iso 列には ISO 8601 文字列ではなく秒数が出力されます。

## 注意事項

- 動画の分類基準は 60 秒以下を Shorts、61 秒以上を Long としています
- 動画数が多いチャンネルでは API 呼び出し回数が増えます
- API の利用制限やクォータ消費に注意してください
- CHANNEL_ID を空にした場合、コードは mine=true でチャンネル解決を試みます。API キーのみの利用では期待通り動かないことがあるため、通常は CHANNEL_ID を明示してください

## 対象ファイル

- メインスクリプト: [youtube_views.py](youtube_views.py)
- 依存関係定義: [pyproject.toml](pyproject.toml)