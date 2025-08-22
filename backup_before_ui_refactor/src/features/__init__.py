# -*- coding: utf-8 -*-
"""
功能模块 - 业务功能实现
提供各种股票分析和监控功能
"""

from .realtime_monitor import RealtimeMonitor
from .historical_analysis import HistoricalAnalysis
from .market_overview import MarketOverview
from .stock_comparison import StockComparison
from .sector_analysis import SectorAnalysis
from .technical_indicators import TechnicalIndicators
from .data_export import (
    DataExporter,
    ExportFormat,
    ExportConfig,
    ExportResult,
    export_stock_data,
    export_analysis_report,
    export_comparison_result
)
from .excel_exporter import (
    ExcelExporter,
    export_stock_analysis_excel,
    export_comparison_excel
)
from .csv_json_exporter import (
    CSVJSONExporter,
    export_stock_data_csv,
    export_analysis_result_json,
    create_stock_data_package
)
from .pdf_exporter import (
    PDFReportGenerator,
    generate_stock_analysis_pdf,
    generate_comparison_pdf
)
from .cci_indicator import (
    CCIIndicator,
    CCISignal,
    CCIAnalysis,
    calculate_cci_with_signals
)
from .williams_indicator import (
    WilliamsIndicator,
    WilliamsSignal,
    WilliamsAnalysis,
    calculate_williams_with_signals
)
from .stoch_adx_indicators import (
    StochIndicator,
    ADXIndicator,
    StochSignal,
    ADXSignal,
    StochAnalysis,
    ADXAnalysis,
    calculate_stoch_with_signals,
    calculate_adx_with_signals
)
from .custom_indicator_framework import (
    BaseIndicator,
    FunctionIndicator,
    IndicatorRegistry,
    DynamicCalculationEngine,
    IndicatorCategory,
    ParameterType,
    ParameterDefinition,
    IndicatorMetadata,
    IndicatorResult,
    global_indicator_registry,
    global_calculation_engine,
    register_custom_indicator,
    calculate_custom_indicator,
    list_custom_indicators
)
from .custom_indicator_framework import (
    IndicatorCategory,
    ParameterType,
    ParameterDefinition,
    IndicatorMetadata,
    IndicatorResult,
    BaseIndicator,
    FunctionIndicator,
    IndicatorRegistry,
    DynamicCalculationEngine,
    global_indicator_registry,
    global_calculation_engine,
    register_custom_indicator,
    calculate_custom_indicator,
    list_custom_indicators
)
from .indicator_optimization import (
    OptimizationLevel,
    OptimizationConfig,
    PerformanceMetrics,
    MemoryManager,
    CacheManager,
    VectorizedCalculator,
    ParallelProcessor,
    IndicatorOptimizer,
    global_optimizer
)
from .optimized_indicators import (
    OptimizedTechnicalIndicators,
    optimized_indicators
)
from .backtesting_engine import (
    BacktestingEngine,
    BacktestConfig,
    SignalGenerator,
    RiskManager,
    Order,
    Position,
    Trade,
    Portfolio,
    OrderType,
    OrderSide,
    OrderStatus,
    PositionSide
)
from .signal_generators import (
    MovingAverageCrossoverSignal,
    RSISignal,
    MACDSignal,
    BollingerBandsSignal,
    KDJSignal,
    CompositeSignal,
    TrendFollowingSignal,
    create_ma_crossover_signal,
    create_rsi_signal,
    create_macd_signal,
    create_bollinger_signal,
    create_kdj_signal,
    create_default_composite_signal
)
from .strategy_templates import (
    BaseStrategy,
    StrategyConfig,
    DualMovingAverageStrategy,
    RSIReversalStrategy,
    BollingerBreakoutStrategy,
    MACDDivergenceStrategy,
    KDJOscillatorStrategy,
    MultiIndicatorStrategy,
    TrendFollowingStrategy,
    StrategyManager,
    StrategyFactory,
    global_strategy_manager,
    create_strategy,
    get_available_strategies,
    run_strategy_backtest
)
from .risk_management import (
    AdvancedRiskManager,
    RiskConfig,
    RiskLevel,
    RiskMetrics,
    PositionRisk,
    StopLossType,
    TakeProfitType,
    create_risk_manager,
    calculate_optimal_position_size
)
from .backtest_analyzer import (
    BacktestAnalyzer,
    PerformanceMetrics,
    TradeAnalysis,
    DrawdownPeriod,
    analyze_backtest,
    compare_backtest_strategies,
    calculate_performance_metrics
)
from .backtest_report_generator import (
    BacktestReportGenerator,
    generate_backtest_report,
    create_quick_performance_chart
)

__all__ = [
    "RealtimeMonitor",
    "HistoricalAnalysis",
    "MarketOverview",
    "StockComparison",
    "SectorAnalysis",
    "TechnicalIndicators",
    "DataExporter",
    "ExportFormat",
    "ExportConfig",
    "ExportResult",
    "export_stock_data",
    "export_analysis_report",
    "export_comparison_result",
    "ExcelExporter",
    "export_stock_analysis_excel",
    "export_comparison_excel",
    "CSVJSONExporter",
    "export_stock_data_csv",
    "export_analysis_result_json",
    "create_stock_data_package",
    "PDFReportGenerator",
    "generate_stock_analysis_pdf",
    "generate_comparison_pdf",
    "CCIIndicator",
    "CCISignal",
    "CCIAnalysis",
    "calculate_cci_with_signals",
    "WilliamsIndicator",
    "WilliamsSignal",
    "WilliamsAnalysis",
    "calculate_williams_with_signals",
    "StochIndicator",
    "ADXIndicator",
    "StochSignal",
    "ADXSignal",
    "StochAnalysis",
    "ADXAnalysis",
    "calculate_stoch_with_signals",
    "calculate_adx_with_signals",
    "BaseIndicator",
    "FunctionIndicator",
    "IndicatorRegistry",
    "DynamicCalculationEngine",
    "IndicatorCategory",
    "ParameterType",
    "ParameterDefinition",
    "IndicatorMetadata",
    "IndicatorResult",
    "global_indicator_registry",
    "global_calculation_engine",
    "register_custom_indicator",
    "calculate_custom_indicator",
    "list_custom_indicators",
    "OptimizationLevel",
    "OptimizationConfig",
    "PerformanceMetrics",
    "MemoryManager",
    "CacheManager",
    "VectorizedCalculator",
    "ParallelProcessor",
    "IndicatorOptimizer",
    "global_optimizer",
    "OptimizedTechnicalIndicators",
    "optimized_indicators",
    # 回测引擎
    "BacktestingEngine",
    "BacktestConfig",
    "SignalGenerator",
    "RiskManager",
    "Order",
    "Position",
    "Trade",
    "Portfolio",
    "OrderType",
    "OrderSide",
    "OrderStatus",
    "PositionSide",
    # 信号生成器
    "MovingAverageCrossoverSignal",
    "RSISignal",
    "MACDSignal",
    "BollingerBandsSignal",
    "KDJSignal",
    "CompositeSignal",
    "TrendFollowingSignal",
    "create_ma_crossover_signal",
    "create_rsi_signal",
    "create_macd_signal",
    "create_bollinger_signal",
    "create_kdj_signal",
    "create_default_composite_signal",
    # 策略模板
    "BaseStrategy",
    "StrategyConfig",
    "DualMovingAverageStrategy",
    "RSIReversalStrategy",
    "BollingerBreakoutStrategy",
    "MACDDivergenceStrategy",
    "KDJOscillatorStrategy",
    "MultiIndicatorStrategy",
    "TrendFollowingStrategy",
    "StrategyManager",
    "StrategyFactory",
    "global_strategy_manager",
    "create_strategy",
    "get_available_strategies",
    "run_strategy_backtest",
    # 风险管理
    "AdvancedRiskManager",
    "RiskConfig",
    "RiskLevel",
    "RiskMetrics",
    "PositionRisk",
    "StopLossType",
    "TakeProfitType",
    "create_risk_manager",
    "calculate_optimal_position_size",
    # 回测分析
    "BacktestAnalyzer",
    "PerformanceMetrics",
    "TradeAnalysis",
    "DrawdownPeriod",
    "analyze_backtest",
    "compare_backtest_strategies",
    "calculate_performance_metrics",
    # 回测报告生成
    "BacktestReportGenerator",
    "generate_backtest_report",
    "create_quick_performance_chart",
]
