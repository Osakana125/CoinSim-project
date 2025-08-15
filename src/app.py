import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import sys

# パスを追加
sys.path.append(os.path.join(os.path.dirname(__file__)))

from data_loader import DataLoader
from indicators import TechnicalIndicators
from simulator import TradingSimulator
from visualizer import ChartVisualizer
from utils import format_currency, calculate_performance_metrics
from strategies import StrategyManager
from detailed_analyzer import DetailedAnalyzer
from styles import (
    apply_dark_theme, create_header, create_metric_card, 
    create_strategy_card, create_success_message, create_warning_message, 
    create_error_message, add_custom_icons
)
from live_trading_ui import render_live_trading_page

def main():
    st.set_page_config(
        page_title="CryptoSim Pro - 仮想通貨トレードシミュレーター",
        page_icon="�",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # ダークテーマとカスタムスタイルを適用
    apply_dark_theme()
    add_custom_icons()
    
    # カスタムヘッダーを表示
    create_header()
    
    # ページ選択
    st.markdown("""
    <div class="metric-card fade-in" style="margin-bottom: 30px;">
        <h3 style="color: #5c6bc0; text-align: center; margin: 0;">
            📊 トレーディングプラットフォーム選択
        </h3>
    </div>
    """, unsafe_allow_html=True)
    
    # タブでページを分離
    tab1, tab2 = st.tabs(["📈 バックテストシミュレーション", "🔴 ライブトレーディング"])
    
    with tab1:
        render_backtest_page()
    
    with tab2:
        render_live_trading_page()

def render_backtest_page():
    """バックテストページを描画"""
    st.markdown("## 📈 バックテストシミュレーション")
    st.markdown("過去のデータを使用して戦略の有効性を検証")
    
    # メインコンテンツエリア
    st.markdown('<div class="fade-in">', unsafe_allow_html=True)
    
    # サイドバーでパラメータ設定
    with st.sidebar:
        st.markdown("### ⚙️ 設定パラメータ")
        st.markdown("---")
        
        # データ生成セクション
        st.markdown("### 📊 データ生成")
        if st.button("🎲 サンプルデータを生成", use_container_width=True):
            with st.spinner("データを生成中..."):
                data_loader = DataLoader()
                try:
                    st.session_state.market_data = data_loader.generate_sample_data()
                    create_success_message("サンプルデータが正常に生成されました！")
                except Exception as e:
                    create_error_message(f"データ生成に失敗しました: {str(e)}")
        
        st.markdown("---")
        
        # 戦略選択
        st.markdown("### 🎯 戦略選択")
        strategy_manager = StrategyManager()
        available_strategies = strategy_manager.get_available_strategies()
        
        # 戦略の説明を含むセレクトボックス
        strategy_descriptions = {
            "ma_cross": "📈 移動平均線クロス - ゴールデンクロス・デッドクロスで売買",
            "rsi": "📊 RSI戦略 - 過熱・売られすぎで逆張り",
            "macd": "🌊 MACD戦略 - トレンドフォローで売買",
            "bollinger_bands": "📉 ボリンジャーバンド - バンドタッチで逆張り",
            "hybrid": "🚀 ハイブリッド戦略 - 複数指標の組み合わせ"
        }
        
        selected_strategy_key = st.selectbox(
            "トレード戦略を選択",
            options=list(available_strategies.keys()),
            format_func=lambda x: strategy_descriptions.get(x, available_strategies[x]),
            index=4  # デフォルトでハイブリッド戦略
        )
        
        # 選択された戦略の詳細説明
        strategy_details = {
            "ma_cross": "短期と長期の移動平均線の交差を利用した基本的なトレンドフォロー戦略",
            "rsi": "RSI指標を使用した逆張り戦略。過買い・過売り水準での反転を狙います",
            "macd": "MACD指標のシグナル交差を利用したモメンタム戦略",
            "bollinger_bands": "ボリンジャーバンドのタッチを利用した平均回帰戦略",
            "hybrid": "移動平均線とRSIを組み合わせた高度な戦略"
        }
        
        st.info(f"💡 **戦略詳細:** {strategy_details.get(selected_strategy_key, '')}")
        
        st.markdown("---")
        
        # データ設定
        st.markdown("### 📈 マーケット設定")
        currency_pair = st.selectbox(
            "🪙 通貨ペア",
            ["BTC/USDT", "ETH/USDT", "ADA/USDT", "SOL/USDT", "DOGE/USDT"],
            index=0
        )
        
        timeframe = st.selectbox(
            "⏰ 時間足",
            ["1h", "4h", "1d"],
            index=1,
            help="バックテストに使用する時間足を選択"
        )
        
        # 期間設定
        end_date = st.date_input(
            "📅 終了日",
            value=datetime.now().date(),
            max_value=datetime.now().date(),
            help="バックテストの終了日を設定"
        )
        
        start_date = st.date_input(
            "📅 開始日",
            value=end_date - timedelta(days=365),
            max_value=end_date,
            help="バックテストの開始日を設定"
        )
        
        # 期間の日数を表示
        period_days = (end_date - start_date).days
        st.markdown(f"📊 **分析期間:** {period_days}日間")
        
        st.markdown("---")
        
        # 初期設定
        st.markdown("### 💰 資金設定")
        initial_capital = st.number_input(
            "💵 初期資金 (USDT)",
            min_value=100.0,
            value=10000.0,
            step=100.0,
            help="シミュレーション開始時の資金"
        )
        
        trade_amount_type = st.radio(
            "💹 取引量設定",
            ["固定額", "資金割合"],
            help="各取引での投資額の決定方法"
        )
        
        if trade_amount_type == "固定額":
            trade_amount = st.number_input(
                "1回あたりの取引額 (USDT)",
                min_value=10.0,
                value=1000.0,
                step=10.0
            )
            trade_percentage = None
        else:
            trade_percentage = st.slider(
                "資金に対する割合 (%)",
                min_value=1,
                max_value=100,
                value=10
            )
            trade_amount = None
        
        # 戦略固有のパラメータ設定
        st.subheader("📊 戦略パラメータ")
        strategy_params = {}
        selected_strategy = strategy_manager.get_strategy(selected_strategy_key)
        
        if selected_strategy:
            required_params = selected_strategy.get_required_params()
            
            st.markdown("#### 🔧 戦略パラメータ")
            for param_name, param_config in required_params.items():
                param_display_name = param_name.replace('_', ' ').title()
                if param_config['type'] == 'int':
                    strategy_params[param_name] = st.number_input(
                        f"⚙️ {param_display_name}",
                        min_value=param_config['min'],
                        max_value=param_config['max'],
                        value=param_config['default'],
                        step=1,
                        help=f"推奨範囲: {param_config['min']}-{param_config['max']}"
                    )
                elif param_config['type'] == 'float':
                    strategy_params[param_name] = st.number_input(
                        f"⚙️ {param_display_name}",
                        min_value=param_config['min'],
                        max_value=param_config['max'],
                        value=param_config['default'],
                        step=0.1,
                        help=f"推奨範囲: {param_config['min']}-{param_config['max']}"
                    )
        
        st.markdown("---")
        
        # リスク管理設定
        st.markdown("### ⚠️ リスク管理設定")
        stop_loss_pct = st.slider(
            "🛑 ストップロス率 (%)",
            min_value=1.0,
            max_value=20.0,
            value=5.0,
            step=0.5,
            help="損失がこの割合に達した時点で強制決済"
        )
        
        take_profit_pct = st.slider(
            "🎯 テイクプロフィット率 (%)",
            min_value=1.0,
            max_value=50.0,
            value=10.0,
            step=0.5,
            help="利益がこの割合に達した時点で利益確定"
        )
        
        fee_rate = st.slider(
            "💳 取引手数料率 (%)",
            min_value=0.01,
            max_value=1.0,
            value=0.075,
            step=0.005,
            help="売買時にかかる手数料（一般的な取引所は0.05-0.1%）"
        )
        
        st.markdown("---")
        
        # 実行ボタンセクション
        st.markdown("### 🚀 シミュレーション実行")
        
        # メインシミュレーションボタン
        if st.button("🚀 シミュレーション実行", type="primary", use_container_width=True):
            st.session_state.run_simulation = True
        
        st.markdown("**または**")
        
        # 複数戦略比較ボタン
        if st.button("📊 全戦略比較実行", use_container_width=True):
            st.session_state.run_all_strategies = True
    
    # メインエリア
    if hasattr(st.session_state, 'generate_sample_data') and st.session_state.generate_sample_data:
        generate_sample_data(currency_pair, timeframe, start_date, end_date)
        st.session_state.generate_sample_data = False
    
    if hasattr(st.session_state, 'run_simulation') and st.session_state.run_simulation:
        run_simulation(
            currency_pair, timeframe, start_date, end_date,
            initial_capital, trade_amount, trade_percentage,
            selected_strategy_key, strategy_params,
            stop_loss_pct, take_profit_pct, fee_rate
        )
        st.session_state.run_simulation = False
    elif hasattr(st.session_state, 'run_all_strategies') and st.session_state.run_all_strategies:
        run_all_strategies_comparison(
            currency_pair, timeframe, start_date, end_date,
            initial_capital, trade_amount, trade_percentage,
            stop_loss_pct, take_profit_pct, fee_rate
        )
        st.session_state.run_all_strategies = False
    else:
        # 初期表示
        show_welcome_message()

def generate_sample_data(currency_pair, timeframe, start_date, end_date):
    """サンプルデータを生成する"""
    st.header("📈 サンプルデータ生成")
    
    with st.spinner("サンプルデータを生成中..."):
        try:
            data_loader = DataLoader()
            data = data_loader.generate_sample_data(
                currency_pair, timeframe, start_date, end_date
            )
            
            st.success(f"サンプルデータを生成しました（{len(data)}件のデータ）")
            
            # データプレビュー
            st.subheader("データプレビュー")
            st.dataframe(data.head(10))
            
            # 基本的なチャート表示
            fig = go.Figure(data=go.Candlestick(
                x=data.index,
                open=data['open'],
                high=data['high'],
                low=data['low'],
                close=data['close']
            ))
            
            fig.update_layout(
                title=f"{currency_pair} - {timeframe} ローソク足チャート",
                xaxis_title="日時",
                yaxis_title="価格 (USDT)",
                height=600
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
        except Exception as e:
            st.error(f"サンプルデータの生成に失敗しました: {str(e)}")

def run_simulation(currency_pair, timeframe, start_date, end_date,
                  initial_capital, trade_amount, trade_percentage,
                  selected_strategy_key, strategy_params,
                  stop_loss_pct, take_profit_pct, fee_rate):
    """シミュレーションを実行する"""
    
    st.header("🚀 シミュレーション結果")
    
    with st.spinner("シミュレーションを実行中..."):
        try:
            # データ読み込み
            data_loader = DataLoader()
            data = data_loader.load_data(currency_pair, timeframe, start_date, end_date)
            
            if data is None or len(data) == 0:
                st.error("データが見つかりません。先にサンプルデータを生成してください。")
                return
            
            # 戦略とシミュレーター準備
            strategy_manager = StrategyManager()
            selected_strategy = strategy_manager.get_strategy(selected_strategy_key)
            
            simulator = TradingSimulator(
                initial_capital=initial_capital,
                trade_amount=trade_amount,
                trade_percentage=trade_percentage,
                stop_loss_pct=stop_loss_pct / 100,
                take_profit_pct=take_profit_pct / 100,
                fee_rate=fee_rate / 100
            )
            
            # シミュレーション実行
            results = simulator.run_simulation(data, selected_strategy, **strategy_params)
            
            # 詳細分析
            analyzer = DetailedAnalyzer()
            detailed_analysis = analyzer.generate_comprehensive_report(
                results, results['trades'], results['equity_curve'], 
                selected_strategy.get_strategy_name()
            )
            
            # 結果表示
            display_detailed_results(data, results, detailed_analysis, currency_pair, timeframe)
            
        except Exception as e:
            st.error(f"シミュレーションの実行に失敗しました: {str(e)}")
            st.exception(e)

def run_all_strategies_comparison(currency_pair, timeframe, start_date, end_date,
                                initial_capital, trade_amount, trade_percentage,
                                stop_loss_pct, take_profit_pct, fee_rate):
    """全戦略の比較実行"""
    
    st.header("📊 全戦略比較結果")
    
    with st.spinner("全戦略のシミュレーションを実行中..."):
        try:
            # データ読み込み
            data_loader = DataLoader()
            data = data_loader.load_data(currency_pair, timeframe, start_date, end_date)
            
            if data is None or len(data) == 0:
                st.error("データが見つかりません。先にサンプルデータを生成してください。")
                return
            
            strategy_manager = StrategyManager()
            available_strategies = strategy_manager.get_available_strategies()
            all_results = []
            
            # 各戦略でシミュレーション実行
            progress_bar = st.progress(0)
            for i, (strategy_key, strategy_name) in enumerate(available_strategies.items()):
                strategy = strategy_manager.get_strategy(strategy_key)
                
                # デフォルトパラメータを使用
                default_params = {}
                required_params = strategy.get_required_params()
                for param_name, param_config in required_params.items():
                    default_params[param_name] = param_config['default']
                
                simulator = TradingSimulator(
                    initial_capital=initial_capital,
                    trade_amount=trade_amount,
                    trade_percentage=trade_percentage,
                    stop_loss_pct=stop_loss_pct / 100,
                    take_profit_pct=take_profit_pct / 100,
                    fee_rate=fee_rate / 100
                )
                
                results = simulator.run_simulation(data, strategy, **default_params)
                
                # 詳細分析
                analyzer = DetailedAnalyzer()
                detailed_analysis = analyzer.generate_comprehensive_report(
                    results, results['trades'], results['equity_curve'], strategy_name
                )
                
                all_results.append(detailed_analysis)
                progress_bar.progress((i + 1) / len(available_strategies))
            
            # 比較結果表示
            display_strategy_comparison(all_results)
            
        except Exception as e:
            st.error(f"戦略比較の実行に失敗しました: {str(e)}")
            st.exception(e)

def display_detailed_results(data, results, detailed_analysis, currency_pair, timeframe):
    """詳細結果をダークテーマで表示する"""
    
    basic_metrics = detailed_analysis['basic_metrics']
    consecutive_stats = detailed_analysis['consecutive_stats']
    monthly_performance = detailed_analysis['monthly_performance']
    recovery_factor = detailed_analysis['recovery_factor']
    duration_analysis = detailed_analysis.get('duration_analysis', {})
    risk_metrics = detailed_analysis.get('risk_metrics', {})
    
    # 成功メッセージ
    create_success_message("シミュレーションが正常に完了しました！")
    
    # パフォーマンス指標をカスタムカードで表示
    st.markdown("""
    <div class="results-table fade-in">
        <h2 style="color: #5c6bc0; text-align: center; margin-bottom: 30px;">
            📊 パフォーマンス分析結果
        </h2>
    </div>
    """, unsafe_allow_html=True)
    
    # 基本パフォーマンス指標
    st.markdown("### � 基本パフォーマンス指標")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        profit_loss = basic_metrics['final_capital'] - basic_metrics.get('initial_capital', 10000)
        delta_return = basic_metrics['total_return']
        create_metric_card(
            "総損益", 
            format_currency(profit_loss),
            delta=delta_return,
            help_text="初期資金からの増減額"
        )
        create_metric_card(
            "最終資産額", 
            format_currency(basic_metrics['final_capital']),
            help_text="シミュレーション終了時の総資産"
        )
    
    with col2:
        create_metric_card(
            "取引回数", 
            str(basic_metrics['total_trades']),
            help_text="実行されたトレードの総数"
        )
        win_rate = basic_metrics['win_rate']
        create_metric_card(
            "勝率", 
            f"{win_rate:.2f}%",
            delta=win_rate - 50,  # 50%を基準とした差分
            help_text="勝利トレードの割合"
        )
    
    with col3:
        pf = basic_metrics['profit_factor']
        create_metric_card(
            "プロフィットファクター", 
            f"{pf:.2f}",
            delta=(pf - 1.0) * 100,  # 1.0を基準とした差分
            help_text="総利益÷総損失（1.0以上が望ましい）"
        )
        dd = basic_metrics['max_drawdown']
        create_metric_card(
            "最大ドローダウン", 
            f"{dd:.2f}%",
            delta=-abs(dd),  # 常に負の値として表示
            help_text="最大の連続損失率"
        )
    
    with col4:
        rf = recovery_factor
        create_metric_card(
            "リカバリーファクター", 
            f"{rf:.2f}",
            delta=(rf - 1.0) * 100,
            help_text="総リターン÷最大ドローダウン"
        )
        create_metric_card(
            "最大連続勝利", 
            str(consecutive_stats['max_consecutive_wins']),
            help_text="連続して勝利したトレードの最大数"
        )
    
    # 詳細リスク指標
    if risk_metrics:
        st.markdown("### ⚠️ 詳細リスク指標")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            annual_return = risk_metrics.get('annual_return', 0)
            create_metric_card(
                "年間リターン", 
                f"{annual_return:.2f}%",
                delta=annual_return,
                help_text="年率換算リターン"
            )
            vol = risk_metrics.get('annual_volatility', 0)
            create_metric_card(
                "年間ボラティリティ", 
                f"{vol:.2f}%",
                help_text="価格変動の激しさ"
            )
        
        with col2:
            sharpe = risk_metrics.get('sharpe_ratio', 0)
            create_metric_card(
                "シャープレシオ", 
                f"{sharpe:.2f}",
                delta=sharpe * 100,
                help_text="リスク調整後リターン（高いほど良い）"
            )
            sortino = risk_metrics.get('sortino_ratio', 0)
            create_metric_card(
                "ソルティノレシオ", 
                f"{sortino:.2f}",
                delta=sortino * 100,
                help_text="下方リスク調整後リターン"
            )
        
        with col3:
            var = risk_metrics.get('var_5_percent', 0)
            create_metric_card(
                "VaR (5%)", 
                f"{var:.2f}%",
                delta=-abs(var),
                help_text="5%確率で発生する最大損失"
            )
            ulcer = risk_metrics.get('ulcer_index', 0)
            create_metric_card(
                "アルサー指数", 
                f"{ulcer:.2f}",
                help_text="ドローダウンの深さと期間を考慮"
            )
        
        with col4:
            if duration_analysis:
                avg_duration = duration_analysis.get('avg_duration_hours', 0)
                create_metric_card(
                    "平均保有時間", 
                    f"{avg_duration:.1f}h",
                    help_text="ポジションの平均保有時間"
                )
                max_duration = duration_analysis.get('max_duration_hours', 0)
                create_metric_card(
                    "最大保有時間", 
                    f"{max_duration:.1f}h",
                    help_text="最長のポジション保有時間"
                )
            else:
                create_metric_card(
                    "最大連続敗北", 
                    str(consecutive_stats['max_consecutive_losses']),
                    help_text="連続して敗北したトレードの最大数"
                )
    
    # 月次パフォーマンス
    if not monthly_performance.empty:
        st.markdown("### 📅 月次パフォーマンス")
        st.dataframe(monthly_performance, use_container_width=True)
        
        # 月次パフォーマンスグラフ
        fig_monthly = go.Figure()
        fig_monthly.add_trace(go.Bar(
            x=monthly_performance['year_month'].astype(str),
            y=monthly_performance['月間損益'],
            name='月間損益',
            marker_color=['green' if x > 0 else 'red' for x in monthly_performance['月間損益']]
        ))
        
        fig_monthly.update_layout(
            title="月間損益推移",
            xaxis_title="月",
            yaxis_title="損益 (USDT)",
            height=400
        )
        
        st.plotly_chart(fig_monthly, use_container_width=True)
    
    # 資産曲線グラフ
    st.subheader("📈 資産曲線")
    equity_chart = create_equity_chart(results['equity_curve'])
    st.plotly_chart(equity_chart, use_container_width=True)
    
    # トレード履歴
    st.subheader("📋 トレード履歴")
    if len(results['trades']) > 0:
        trades_df = pd.DataFrame(results['trades'])
        # 日時フォーマット調整
        trades_df['timestamp'] = pd.to_datetime(trades_df['timestamp']).dt.strftime('%Y-%m-%d %H:%M')
        st.dataframe(trades_df, use_container_width=True)
    else:
        st.info("シミュレーション期間中にトレードは発生しませんでした。")
    
    # チャート分析
    st.subheader("📊 チャート分析")
    chart_visualizer = ChartVisualizer()
    chart = chart_visualizer.create_full_chart(
        data, results['signals'], results['trades'], currency_pair, timeframe
    )
    st.plotly_chart(chart, use_container_width=True)

def display_strategy_comparison(all_results):
    """戦略比較結果を表示"""
    
    st.subheader("🏆 戦略比較サマリー")
    
    # 比較テーブル作成
    analyzer = DetailedAnalyzer()
    comparison_df = analyzer.compare_strategies(all_results)
    
    # 最高パフォーマンス戦略をハイライト
    best_return_idx = comparison_df['総リターン(%)'].idxmax()
    best_sharpe_idx = comparison_df['シャープレシオ'].idxmax()
    best_recovery_idx = comparison_df['リカバリーファクター'].idxmax()
    
    st.markdown(f"""
    **🥇 最高リターン**: {comparison_df.loc[best_return_idx, '戦略名']} ({comparison_df.loc[best_return_idx, '総リターン(%)']:.2f}%)
    
    **📊 最高シャープレシオ**: {comparison_df.loc[best_sharpe_idx, '戦略名']} ({comparison_df.loc[best_sharpe_idx, 'シャープレシオ']:.2f})
    
    **💪 最高リカバリーファクター**: {comparison_df.loc[best_recovery_idx, '戦略名']} ({comparison_df.loc[best_recovery_idx, 'リカバリーファクター']:.2f})
    """)
    
    # 比較テーブル表示
    st.dataframe(comparison_df, use_container_width=True)
    
    # パフォーマンス比較チャート
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=['総リターン(%)', 'シャープレシオ', 'プロフィットファクター', '最大ドローダウン(%)'],
        specs=[[{"type": "bar"}, {"type": "bar"}],
               [{"type": "bar"}, {"type": "bar"}]]
    )
    
    # 総リターン
    fig.add_trace(go.Bar(
        x=comparison_df['戦略名'],
        y=comparison_df['総リターン(%)'],
        name='総リターン',
        showlegend=False,
        marker_color='blue'
    ), row=1, col=1)
    
    # シャープレシオ
    fig.add_trace(go.Bar(
        x=comparison_df['戦略名'],
        y=comparison_df['シャープレシオ'],
        name='シャープレシオ',
        showlegend=False,
        marker_color='green'
    ), row=1, col=2)
    
    # プロフィットファクター
    fig.add_trace(go.Bar(
        x=comparison_df['戦略名'],
        y=comparison_df['プロフィットファクター'],
        name='プロフィットファクター',
        showlegend=False,
        marker_color='orange'
    ), row=2, col=1)
    
    # 最大ドローダウン（負の値なので絶対値）
    fig.add_trace(go.Bar(
        x=comparison_df['戦略名'],
        y=comparison_df['最大ドローダウン(%)'].abs(),
        name='最大ドローダウン',
        showlegend=False,
        marker_color='red'
    ), row=2, col=2)
    
    fig.update_layout(
        title="戦略パフォーマンス比較",
        height=600
    )
    
    st.plotly_chart(fig, use_container_width=True)

def create_equity_chart(equity_curve):
    """資産曲線チャートを作成（ダークテーマ対応）"""
    fig = go.Figure()
    
    # グラデーション効果付きの資産曲線
    fig.add_trace(go.Scatter(
        x=equity_curve.index,
        y=equity_curve.values,
        mode='lines',
        name='💰 資産額',
        line=dict(
            color='#5c6bc0', 
            width=4,
            shape='spline'
        ),
        fill='tonexty',
        fillcolor='rgba(92, 107, 192, 0.1)',
        hovertemplate='<b>資産額</b><br>%{y:,.0f} USDT<br>日時: %{x}<extra></extra>'
    ))
    
    # 初期資金ライン
    initial_value = equity_curve.iloc[0] if len(equity_curve) > 0 else 10000
    fig.add_hline(
        y=initial_value,
        line=dict(dash="dash", color="#ff9800", width=2),
        annotation_text=f"📊 初期資金: {initial_value:,.0f} USDT"
    )
    
    fig.update_layout(
        title={
            'text': "📈 資産曲線推移",
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'color': '#5c6bc0'}
        },
        xaxis_title="📅 日時",
        yaxis_title="💰 資産額 (USDT)",
        height=500,
        showlegend=True,
        hovermode='x unified',
        paper_bgcolor='#1a1a1a',
        plot_bgcolor='#2d2d2d',
        font_color='#ffffff',
        xaxis=dict(
            gridcolor='#444444',
            linecolor='#666666'
        ),
        yaxis=dict(
            gridcolor='#444444',
            linecolor='#666666'
        )
    )
    
    return fig

def show_welcome_message():
    """ウェルカムメッセージをダークテーマで表示"""
    
    # ダッシュボード概要
    st.markdown("""
    <div class="metric-card fade-in">
        <h2 style="color: #5c6bc0; text-align: center; margin-bottom: 20px;">
            🎯 インテリジェント仮想通貨トレードシミュレーター
        </h2>
        <p style="text-align: center; font-size: 1.1rem; color: #e0e0e0; line-height: 1.6;">
            機械学習とテクニカル分析を融合した高度なバックテストプラットフォーム
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # 主要機能カード
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="strategy-card fade-in">
            <h3>� 高度な戦略分析</h3>
            <ul style="color: #c5cae9; margin: 0; padding-left: 20px;">
                <li>5つの検証済み戦略</li>
                <li>リアルタイムシグナル</li>
                <li>リスク調整後リターン</li>
                <li>月次パフォーマンス分析</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="strategy-card fade-in">
            <h3>📊 詳細リスク分析</h3>
            <ul style="color: #c5cae9; margin: 0; padding-left: 20px;">
                <li>シャープ・ソルティノレシオ</li>
                <li>VaR計算</li>
                <li>ドローダウン分析</li>
                <li>リカバリーファクター</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="strategy-card fade-in">
            <h3>🔍 インテリジェント比較</h3>
            <ul style="color: #c5cae9; margin: 0; padding-left: 20px;">
                <li>複数戦略の一括実行</li>
                <li>パフォーマンス比較</li>
                <li>最適戦略の特定</li>
                <li>リスクリターン分析</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    # クイックスタートガイド
    st.markdown("""
    <div class="metric-card fade-in" style="margin-top: 30px;">
        <h3 style="color: #5c6bc0; margin-bottom: 20px;">⚡ クイックスタート</h3>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px;">
            <div style="background: linear-gradient(135deg, #1a237e 0%, #283593 100%); padding: 15px; border-radius: 8px;">
                <strong style="color: #e8eaf6;">STEP 1</strong><br>
                <span style="color: #c5cae9;">🎲 サンプルデータを生成</span>
            </div>
            <div style="background: linear-gradient(135deg, #283593 0%, #3949ab 100%); padding: 15px; border-radius: 8px;">
                <strong style="color: #e8eaf6;">STEP 2</strong><br>
                <span style="color: #c5cae9;">🎯 戦略を選択・設定</span>
            </div>
            <div style="background: linear-gradient(135deg, #3949ab 0%, #5c6bc0 100%); padding: 15px; border-radius: 8px;">
                <strong style="color: #e8eaf6;">STEP 3</strong><br>
                <span style="color: #c5cae9;">🚀 シミュレーション実行</span>
            </div>
            <div style="background: linear-gradient(135deg, #5c6bc0 0%, #7986cb 100%); padding: 15px; border-radius: 8px;">
                <strong style="color: #e8eaf6;">STEP 4</strong><br>
                <span style="color: #c5cae9;">📊 結果分析・比較</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # 利用可能な戦略の詳細
    st.markdown("""
    <div class="results-table fade-in" style="margin-top: 30px;">
        <h3 style="color: #5c6bc0; margin-bottom: 20px;">🎯 利用可能な戦略</h3>
    </div>
    """, unsafe_allow_html=True)
    
    # 戦略カード
    strategies = [
        ("📈 移動平均クロス", "ゴールデンクロス・デッドクロスによるトレンドフォロー戦略"),
        ("📊 RSI戦略", "相対強度指数による過熱・売られすぎを利用した逆張り戦略"),
        ("🌊 MACD戦略", "MACDクロスによるモメンタム・トレンド戦略"),
        ("📉 ボリンジャーバンド", "統計的価格チャネルによる平均回帰戦略"),
        ("🚀 ハイブリッド戦略", "移動平均線とRSIを組み合わせた高度な複合戦略")
    ]
    
    cols = st.columns(2)
    for i, (name, description) in enumerate(strategies):
        with cols[i % 2]:
            create_strategy_card(name, description)
    
    # リスク警告
    st.markdown("""
    <div class="warning-message fade-in" style="margin-top: 30px;">
        <strong>⚠️ 重要な注意事項</strong><br>
        • このツールはシミュレーション専用です<br>
        • 過去のパフォーマンスは将来の結果を保証しません<br>
        • 実際の投資判断には使用しないでください<br>
        • 仮想通貨投資には高いリスクが伴います
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
