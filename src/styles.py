"""
UIスタイリング設定
ダークテーマとモダンなデザインを提供
"""

import streamlit as st

def apply_dark_theme():
    """ダークテーマのCSSを適用"""
    st.markdown("""
    <style>
    /* メインのダークテーマ設定 */
    .main {
        background: linear-gradient(135deg, #0c0c0c 0%, #1a1a1a 50%, #0f0f0f 100%);
        color: #ffffff;
    }
    
    /* サイドバーのスタイリング */
    .css-1d391kg {
        background: linear-gradient(180deg, #1e1e1e 0%, #2d2d2d 100%);
        border-right: 2px solid #333;
    }
    
    /* ヘッダーのスタイリング */
    .main-header {
        background: linear-gradient(90deg, #1a237e 0%, #3949ab 50%, #5c6bc0 100%);
        padding: 20px;
        border-radius: 15px;
        margin-bottom: 30px;
        box-shadow: 0 8px 32px rgba(25, 35, 126, 0.3);
        text-align: center;
        border: 1px solid rgba(89, 107, 192, 0.2);
    }
    
    .main-header h1 {
        color: #ffffff;
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
    }
    
    .main-header p {
        color: #e8eaf6;
        font-size: 1.2rem;
        margin: 10px 0 0 0;
        opacity: 0.9;
    }
    
    /* メトリクスカードのスタイリング */
    .metric-card {
        background: linear-gradient(135deg, #2d2d2d 0%, #3d3d3d 100%);
        padding: 20px;
        border-radius: 12px;
        margin: 10px 0;
        border: 1px solid #444;
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
        transition: all 0.3s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(0,0,0,0.4);
        border-color: #5c6bc0;
    }
    
    /* 戦略選択カードのスタイリング */
    .strategy-card {
        background: linear-gradient(135deg, #1a237e 0%, #283593 100%);
        padding: 20px;
        border-radius: 15px;
        margin: 15px 0;
        border: 1px solid #3949ab;
        box-shadow: 0 6px 20px rgba(25, 35, 126, 0.3);
        color: white;
    }
    
    .strategy-card h3 {
        color: #e8eaf6;
        margin-top: 0;
        font-size: 1.4rem;
        font-weight: 600;
    }
    
    .strategy-card p {
        color: #c5cae9;
        margin-bottom: 0;
        line-height: 1.6;
    }
    
    /* ボタンのスタイリング */
    .stButton > button {
        background: linear-gradient(45deg, #1a237e 0%, #3949ab 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 20px;
        font-weight: 600;
        transition: all 0.3s ease;
        box-shadow: 0 3px 10px rgba(25, 35, 126, 0.3);
    }
    
    .stButton > button:hover {
        background: linear-gradient(45deg, #283593 0%, #5c6bc0 100%);
        transform: translateY(-1px);
        box-shadow: 0 5px 15px rgba(25, 35, 126, 0.4);
    }
    
    /* セレクトボックスのスタイリング */
    .stSelectbox > div > div {
        background-color: #2d2d2d;
        border: 1px solid #555;
        border-radius: 8px;
        color: white;
    }
    
    /* 数値入力のスタイリング */
    .stNumberInput > div > div > input {
        background-color: #2d2d2d;
        border: 1px solid #555;
        border-radius: 8px;
        color: white;
    }
    
    /* チャートコンテナのスタイリング */
    .chart-container {
        background: linear-gradient(135deg, #1e1e1e 0%, #2d2d2d 100%);
        padding: 20px;
        border-radius: 15px;
        margin: 20px 0;
        border: 1px solid #444;
        box-shadow: 0 6px 20px rgba(0,0,0,0.3);
    }
    
    /* 結果テーブルのスタイリング */
    .results-table {
        background: linear-gradient(135deg, #1a1a1a 0%, #2d2d2d 100%);
        border-radius: 12px;
        padding: 20px;
        margin: 20px 0;
        border: 1px solid #444;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }
    
    /* 成功メッセージのスタイリング */
    .success-message {
        background: linear-gradient(45deg, #1b5e20 0%, #2e7d32 100%);
        color: white;
        padding: 15px;
        border-radius: 10px;
        margin: 15px 0;
        border-left: 4px solid #4caf50;
        box-shadow: 0 3px 10px rgba(27, 94, 32, 0.3);
    }
    
    /* 警告メッセージのスタイリング */
    .warning-message {
        background: linear-gradient(45deg, #e65100 0%, #ff9800 100%);
        color: white;
        padding: 15px;
        border-radius: 10px;
        margin: 15px 0;
        border-left: 4px solid #ff9800;
        box-shadow: 0 3px 10px rgba(230, 81, 0, 0.3);
    }
    
    /* エラーメッセージのスタイリング */
    .error-message {
        background: linear-gradient(45deg, #c62828 0%, #e53935 100%);
        color: white;
        padding: 15px;
        border-radius: 10px;
        margin: 15px 0;
        border-left: 4px solid #f44336;
        box-shadow: 0 3px 10px rgba(198, 40, 40, 0.3);
    }
    
    /* プログレスバーのスタイリング */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, #1a237e 0%, #3949ab 100%);
        border-radius: 10px;
    }
    
    /* タブのスタイリング */
    .stTabs [data-baseweb="tab-list"] {
        background-color: #2d2d2d;
        border-radius: 10px;
        padding: 5px;
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        color: #ffffff;
        border-radius: 8px;
        margin: 0 2px;
        transition: all 0.3s ease;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(45deg, #1a237e 0%, #3949ab 100%);
        color: white;
    }
    
    /* スライダーのスタイリング */
    .stSlider > div > div > div {
        background: linear-gradient(90deg, #1a237e 0%, #3949ab 100%);
    }
    
    /* カスタムアイコンのスタイリング */
    .custom-icon {
        font-size: 1.5rem;
        margin-right: 10px;
        color: #5c6bc0;
    }
    
    /* アニメーション効果 */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(20px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    .fade-in {
        animation: fadeIn 0.6s ease-out;
    }
    
    /* レスポンシブデザイン */
    @media (max-width: 768px) {
        .main-header h1 {
            font-size: 2rem;
        }
        
        .main-header p {
            font-size: 1rem;
        }
        
        .metric-card {
            padding: 15px;
        }
        
        .strategy-card {
            padding: 15px;
        }
    }
    
    /* スクロールバーのスタイリング */
    ::-webkit-scrollbar {
        width: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: #1a1a1a;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(180deg, #3949ab 0%, #1a237e 100%);
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(180deg, #5c6bc0 0%, #3949ab 100%);
    }
    </style>
    """, unsafe_allow_html=True)

def create_header():
    """カスタムヘッダーを作成"""
    st.markdown("""
    <div class="main-header fade-in">
        <h1>🚀 CryptoSim Pro</h1>
        <p>インテリジェント仮想通貨トレードシミュレーター</p>
    </div>
    """, unsafe_allow_html=True)

def create_metric_card(title, value, delta=None, help_text=None):
    """カスタムメトリクスカードを作成"""
    delta_html = ""
    if delta is not None:
        delta_color = "#4caf50" if delta >= 0 else "#f44336"
        delta_arrow = "↗" if delta >= 0 else "↘"
        delta_html = f'<span style="color: {delta_color}; font-size: 0.9rem;">{delta_arrow} {delta:.2f}%</span>'
    
    help_html = ""
    if help_text:
        help_html = f'<div style="font-size: 0.8rem; color: #aaa; margin-top: 5px;">{help_text}</div>'
    
    st.markdown(f"""
    <div class="metric-card fade-in">
        <h3 style="color: #5c6bc0; margin: 0 0 10px 0; font-size: 1rem;">{title}</h3>
        <div style="display: flex; align-items: baseline; gap: 10px;">
            <span style="font-size: 1.8rem; font-weight: 700; color: #ffffff;">{value}</span>
            {delta_html}
        </div>
        {help_html}
    </div>
    """, unsafe_allow_html=True)

def create_strategy_card(title, description, is_selected=False):
    """戦略選択カードを作成"""
    border_style = "border: 2px solid #4caf50;" if is_selected else "border: 1px solid #3949ab;"
    
    st.markdown(f"""
    <div class="strategy-card fade-in" style="{border_style}">
        <h3>{title}</h3>
        <p>{description}</p>
    </div>
    """, unsafe_allow_html=True)

def create_success_message(message):
    """成功メッセージを作成"""
    st.markdown(f"""
    <div class="success-message fade-in">
        <strong>✅ 成功:</strong> {message}
    </div>
    """, unsafe_allow_html=True)

def create_warning_message(message):
    """警告メッセージを作成"""
    st.markdown(f"""
    <div class="warning-message fade-in">
        <strong>⚠️ 警告:</strong> {message}
    </div>
    """, unsafe_allow_html=True)

def create_error_message(message):
    """エラーメッセージを作成"""
    st.markdown(f"""
    <div class="error-message fade-in">
        <strong>❌ エラー:</strong> {message}
    </div>
    """, unsafe_allow_html=True)

def create_chart_container():
    """チャートコンテナのスタイルを適用"""
    return "chart-container"

def create_results_container():
    """結果表示コンテナのスタイルを適用"""
    return "results-table"

def add_custom_icons():
    """カスタムアイコンのスタイルを追加"""
    st.markdown("""
    <style>
    .icon-rocket::before { content: "🚀"; }
    .icon-chart::before { content: "📈"; }
    .icon-money::before { content: "💰"; }
    .icon-settings::before { content: "⚙️"; }
    .icon-analysis::before { content: "🔍"; }
    .icon-strategy::before { content: "🎯"; }
    </style>
    """, unsafe_allow_html=True)
