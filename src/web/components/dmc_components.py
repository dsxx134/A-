"""
A股数据可视化平台 - DMC组件库
现代化的UI组件集合，基于Dash Mantine Components
"""

import dash_mantine_components as dmc
from dash import html, dcc
from dash_iconify import DashIconify
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict, List, Any, Optional, Union
import logging

logger = logging.getLogger(__name__)

class DMCComponents:
    """DMC组件库 - 提供统一的现代化组件"""
    
    @staticmethod
    def create_metric_card(
        title: str,
        value: Union[str, float, int],
        subtitle: str = "",
        icon: str = "tabler:trending-up",
        color: str = "blue",
        change: Optional[float] = None,
        trend: Optional[str] = None
    ) -> dmc.Card:
        """
        创建指标卡片
        
        Args:
            title: 标题
            value: 数值
            subtitle: 副标题
            icon: 图标
            color: 颜色
            change: 变化值
            trend: 趋势方向 (up/down)
            
        Returns:
            DMC Card组件
        """
        # 格式化数值
        if isinstance(value, (int, float)):
            if abs(value) >= 1e8:
                formatted_value = f"{value/1e8:.2f}亿"
            elif abs(value) >= 1e4:
                formatted_value = f"{value/1e4:.2f}万"
            else:
                formatted_value = f"{value:.2f}"
        else:
            formatted_value = str(value)
        
        # 趋势指示器
        trend_indicator = None
        if change is not None:
            trend_color = "green" if change >= 0 else "red"
            trend_icon = "tabler:arrow-up" if change >= 0 else "tabler:arrow-down"
            trend_indicator = dmc.Group(
                gap="xs",
                children=[
                    DashIconify(icon=trend_icon, width=14, color=trend_color),
                    dmc.Text(
                        f"{change:+.2f}%",
                        size="sm",
                        c=trend_color,
                        fw=500
                    )
                ]
            )
        
        return dmc.Card(
            children=[
                dmc.Group(
                    justify="space-between",
                    align="flex-start",
                    children=[
                        dmc.Stack(
                            gap="xs",
                            children=[
                                dmc.Group(
                                    gap="sm",
                                    children=[
                                        DashIconify(icon=icon, width=20, color=color),
                                        dmc.Text(title, size="sm", c="dimmed", fw=500)
                                    ]
                                ),
                                dmc.Text(
                                    formatted_value,
                                    size="xl",
                                    fw=700,
                                    c=color
                                ),
                                dmc.Text(subtitle, size="xs", c="dimmed") if subtitle else None,
                                trend_indicator
                            ]
                        )
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )
    
    @staticmethod
    def create_data_table(
        data: List[Dict],
        columns: List[Dict],
        title: str = "",
        searchable: bool = True,
        sortable: bool = True,
        pagination: bool = True,
        page_size: int = 10
    ) -> dmc.Card:
        """
        创建数据表格
        
        Args:
            data: 数据列表
            columns: 列配置
            title: 表格标题
            searchable: 是否可搜索
            sortable: 是否可排序
            pagination: 是否分页
            page_size: 每页大小
            
        Returns:
            包含表格的Card组件
        """
        # 创建表格头部
        header_cells = []
        for col in columns:
            header_cells.append(
                dmc.TableTh(
                    dmc.Text(col.get("name", col.get("id", "")), fw=600),
                    style={"textAlign": col.get("align", "left")}
                )
            )
        
        # 创建表格行
        rows = []
        for row_data in data[:page_size]:  # 简单分页
            cells = []
            for col in columns:
                col_id = col.get("id", "")
                value = row_data.get(col_id, "")
                
                # 格式化数值
                if col.get("type") == "numeric" and isinstance(value, (int, float)):
                    if col.get("format", {}).get("specifier"):
                        formatted_value = f"{value:.2f}"
                    else:
                        formatted_value = str(value)
                else:
                    formatted_value = str(value)
                
                cells.append(
                    dmc.TableTd(
                        formatted_value,
                        style={"textAlign": col.get("align", "left")}
                    )
                )
            rows.append(dmc.TableTr(cells))
        
        # 搜索框
        search_input = None
        if searchable:
            search_input = dmc.TextInput(
                placeholder="搜索...",
                leftSection=DashIconify(icon="tabler:search", width=16),
                mb="md"
            )
        
        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        # 标题和搜索
                        dmc.Group(
                            justify="space-between",
                            children=[
                                dmc.Title(title, order=4) if title else None,
                                search_input
                            ]
                        ),
                        
                        # 表格
                        dmc.Table(
                            children=[
                                dmc.TableThead(dmc.TableTr(header_cells)),
                                dmc.TableTbody(rows)
                            ],
                            striped=True,
                            highlightOnHover=True,
                            withTableBorder=True,
                            withColumnBorders=True
                        ),
                        
                        # 分页（简化版）
                        dmc.Group(
                            justify="space-between",
                            children=[
                                dmc.Text(f"显示 {min(len(data), page_size)} / {len(data)} 条记录", size="sm", c="dimmed"),
                                dmc.Pagination(total=max(1, len(data) // page_size), value=1, size="sm") if pagination and len(data) > page_size else None
                            ]
                        ) if pagination else None
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )
    
    @staticmethod
    def create_chart_card(
        figure: go.Figure,
        title: str = "",
        subtitle: str = "",
        height: int = 400
    ) -> dmc.Card:
        """
        创建图表卡片
        
        Args:
            figure: Plotly图表对象
            title: 标题
            subtitle: 副标题
            height: 高度
            
        Returns:
            包含图表的Card组件
        """
        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        # 标题区域
                        dmc.Stack(
                            gap="xs",
                            children=[
                                dmc.Title(title, order=4) if title else None,
                                dmc.Text(subtitle, size="sm", c="dimmed") if subtitle else None
                            ]
                        ) if title or subtitle else None,
                        
                        # 图表
                        dcc.Graph(
                            figure=figure,
                            style={"height": f"{height}px"},
                            config={
                                "displayModeBar": True,
                                "displaylogo": False,
                                "modeBarButtonsToRemove": [
                                    "pan2d", "lasso2d", "select2d", "autoScale2d"
                                ]
                            }
                        )
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )
    
    @staticmethod
    def create_status_indicator(
        status: str,
        label: str = "",
        size: str = "sm"
    ) -> dmc.Badge:
        """
        创建状态指示器
        
        Args:
            status: 状态 (online/offline/warning/error)
            label: 标签文本
            size: 大小
            
        Returns:
            Badge组件
        """
        status_config = {
            "online": {"color": "green", "icon": "tabler:circle-check"},
            "offline": {"color": "red", "icon": "tabler:circle-x"},
            "warning": {"color": "yellow", "icon": "tabler:alert-triangle"},
            "error": {"color": "red", "icon": "tabler:exclamation-circle"},
            "loading": {"color": "blue", "icon": "tabler:loader"}
        }
        
        config = status_config.get(status, status_config["offline"])
        
        return dmc.Badge(
            children=[
                DashIconify(icon=config["icon"], width=12),
                label if label else status.title()
            ],
            color=config["color"],
            variant="light",
            size=size,
            leftSection=DashIconify(icon=config["icon"], width=12) if label else None
        )
    
    @staticmethod
    def create_loading_overlay(loading: bool = True, text: str = "加载中...") -> dmc.LoadingOverlay:
        """
        创建加载遮罩
        
        Args:
            loading: 是否显示加载状态
            text: 加载文本
            
        Returns:
            LoadingOverlay组件
        """
        return dmc.LoadingOverlay(
            visible=loading,
            loaderProps={"size": "md", "color": "blue", "variant": "dots"},
            overlayProps={"radius": "sm", "blur": 2}
        )
    
    @staticmethod
    def create_alert(
        message: str,
        title: str = "",
        type: str = "info",
        closable: bool = True
    ) -> dmc.Alert:
        """
        创建警告提示
        
        Args:
            message: 消息内容
            title: 标题
            type: 类型 (info/success/warning/error)
            closable: 是否可关闭
            
        Returns:
            Alert组件
        """
        alert_config = {
            "info": {"color": "blue", "icon": "tabler:info-circle"},
            "success": {"color": "green", "icon": "tabler:check"},
            "warning": {"color": "yellow", "icon": "tabler:alert-triangle"},
            "error": {"color": "red", "icon": "tabler:x"}
        }
        
        config = alert_config.get(type, alert_config["info"])
        
        return dmc.Alert(
            message,
            title=title,
            icon=DashIconify(icon=config["icon"], width=16),
            color=config["color"],
            withCloseButton=closable
        )
    
    @staticmethod
    def create_progress_card(
        title: str,
        progress: float,
        description: str = "",
        color: str = "blue"
    ) -> dmc.Card:
        """
        创建进度卡片
        
        Args:
            title: 标题
            progress: 进度值 (0-100)
            description: 描述
            color: 颜色
            
        Returns:
            Card组件
        """
        return dmc.Card(
            children=[
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Group(
                            justify="space-between",
                            children=[
                                dmc.Text(title, fw=600),
                                dmc.Text(f"{progress:.1f}%", size="sm", c="dimmed")
                            ]
                        ),
                        dmc.Progress(value=progress, color=color, size="lg"),
                        dmc.Text(description, size="sm", c="dimmed") if description else None
                    ]
                )
            ],
            withBorder=True,
            shadow="sm",
            radius="md",
            p="md"
        )
