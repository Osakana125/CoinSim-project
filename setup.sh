#!/bin/bash

echo "仮想通貨トレードシミュレーションアプリのセットアップを開始します..."

echo ""
echo "1. 仮想環境を作成しています..."
python3 -m venv venv

echo ""
echo "2. 仮想環境をアクティベートしています..."
source venv/bin/activate

echo ""
echo "3. 依存関係をインストールしています..."
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "4. テストを実行しています..."
python -m pytest tests/ -v

echo ""
echo "セットアップが完了しました！"
echo ""
echo "アプリケーションを起動するには:"
echo "  source venv/bin/activate"
echo "  streamlit run src/app.py"
echo ""
