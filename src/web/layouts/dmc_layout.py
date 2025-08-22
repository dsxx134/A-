"""
A股数据可视化平台 - DMC现代化布局系统
基于Dash Mantine Components的现代化布局框架
"""

import dash_mantine_components as dmc
from dash import html, dcc, Input, Output, State, callback, clientside_callback
from dash_iconify import DashIconify
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class DMCLayoutManager:
    """DMC布局管理器 - 现代化界面布局系统"""
    
    def __init__(self):
        """初始化DMC布局管理器"""
        self.theme = "light"
        self.sidebar_opened = True
        self.navbar_height = 60
        self.sidebar_width = 280
        
    def create_app_shell(self, content: Any = None) -> dmc.MantineProvider:
        """
        创建基于DMC AppShell的主布局
        
        Args:
            content: 页面内容
            
        Returns:
            DMC MantineProvider包装的完整布局
        """
        return dmc.MantineProvider(
            theme={
                "colorScheme": self.theme,
                "primaryColor": "blue",
                "fontFamily": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
                "headings": {"fontFamily": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"},
                "components": {
                    "Button": {"styles": {"root": {"fontWeight": 500}}},
                    "Card": {"styles": {"root": {"boxShadow": "0 1px 3px rgba(0, 0, 0, 0.12), 0 1px 2px rgba(0, 0, 0, 0.24)"}}},
                    "Paper": {"styles": {"root": {"boxShadow": "0 1px 3px rgba(0, 0, 0, 0.12), 0 1px 2px rgba(0, 0, 0, 0.24)"}}}
                }
            },
            children=[
                
                # AppShell主布局
                dmc.AppShell(
                    id="app-shell",
                    className="app-shell",
                    navbar={
                        "width": self.sidebar_width,
                        "breakpoint": "md",
                        "collapsed": {"mobile": True, "desktop": False}
                    },
                    header={"height": self.navbar_height},
                    children=[
                        # 顶部导航栏
                        dmc.AppShellHeader(
                            children=self._create_navbar(),
                            px="md"
                        ),
                        
                        # 侧边栏
                        dmc.AppShellNavbar(
                            children=self._create_sidebar(),
                            p="md"
                        ),
                        
                        # 主内容区域
                        dmc.AppShellMain(
                            children=[
                                html.Div(
                                    id="page-content",
                                    className="content-area",
                                    children=content or self._create_default_content()
                                )
                            ]
                        )
                    ]
                ),
                
                # 全局存储
                dcc.Store(id="theme-store", data=self.theme),
                dcc.Store(id="sidebar-store", data=self.sidebar_opened),
                dcc.Store(id="global-error-count", data=0),
                dcc.Store(id="network-status-data", data={"is_online": True, "last_check": None}),
                dcc.Store(id="cache-stats-data", data={}),
                
                # URL路由
                dcc.Location(id="url", refresh=False),
                
                # 更新间隔
                dcc.Interval(
                    id="cache-stats-interval",
                    interval=10000,  # 10秒更新一次
                    n_intervals=0
                )
            ]
        )
    
    def _create_navbar(self) -> dmc.Group:
        """创建顶部导航栏"""
        return dmc.Group(
            justify="space-between",
            h="100%",
            children=[
                # 左侧：Logo和标题
                dmc.Group(
                    gap="md",
                    children=[
                        dmc.ActionIcon(
                            DashIconify(icon="tabler:menu-2", width=20),
                            id="navbar-burger",
                            variant="subtle",
                            size="lg",
                            hiddenFrom="md"
                        ),
                        dmc.Group(
                            gap="sm",
                            children=[
                                DashIconify(
                                    icon="tabler:chart-line",
                                    width=28,
                                    color="#1976d2"
                                ),
                                dmc.Text(
                                    "A股数据可视化平台",
                                    className="navbar-brand",
                                    size="lg",
                                    fw=700
                                ),
                                dmc.Badge(
                                    "v3.2.0",
                                    color="blue",
                                    variant="light",
                                    size="sm"
                                )
                            ]
                        )
                    ]
                ),
                
                # 右侧：状态指示器和控制按钮
                dmc.Group(
                    gap="md",
                    children=[
                        # 网络状态
                        html.Div(id="network-status"),
                        
                        # 缓存状态
                        html.Div(id="cache-status"),
                        
                        # 主题切换
                        dmc.ActionIcon(
                            DashIconify(icon="tabler:sun", width=18),
                            id="theme-toggle",
                            variant="subtle",
                            size="lg"
                        ),
                        
                        # 用户菜单
                        dmc.Menu(
                            children=[
                                dmc.MenuTarget(
                                    dmc.ActionIcon(
                                        DashIconify(icon="tabler:user", width=18),
                                        variant="subtle",
                                        size="lg"
                                    )
                                ),
                                dmc.MenuDropdown([
                                    dmc.MenuItem(
                                        "用户设置",
                                        leftSection=DashIconify(icon="tabler:settings", width=16)
                                    ),
                                    dmc.MenuItem(
                                        "帮助",
                                        leftSection=DashIconify(icon="tabler:help", width=16)
                                    ),
                                    dmc.MenuDivider(),
                                    dmc.MenuItem(
                                        "退出",
                                        leftSection=DashIconify(icon="tabler:logout", width=16),
                                        color="red"
                                    )
                                ])
                            ]
                        )
                    ]
                )
            ]
        )
    
    def _create_sidebar(self) -> dmc.Stack:
        """创建侧边栏导航"""
        nav_items = [
            {"label": "首页", "icon": "tabler:home", "href": "/", "id": "nav-home"},
            {"label": "市场", "icon": "tabler:chart-line", "href": "/market", "id": "nav-market"},
            {"label": "股票", "icon": "tabler:trending-up", "href": "/stock", "id": "nav-stock"},
            {"label": "板块", "icon": "tabler:building-bank", "href": "/sector", "id": "nav-sector"},
            {"label": "监控", "icon": "tabler:eye", "href": "/monitor", "id": "nav-monitor"},
            {"label": "系统状态", "icon": "tabler:server", "href": "/system", "id": "nav-system"}
        ]
        
        nav_links = []
        for item in nav_items:
            nav_links.append(
                dmc.NavLink(
                    label=item["label"],
                    leftSection=DashIconify(icon=item["icon"], width=20),
                    href=item["href"],
                    id=item["id"],
                    className="sidebar-nav-link",
                    variant="subtle",
                    active=False
                )
            )
        
        return dmc.Stack(
            gap="xs",
            children=[
                dmc.Text(
                    "导航菜单",
                    size="sm",
                    fw=600,
                    c="dimmed",
                    mb="xs"
                ),
                *nav_links,
                
                dmc.Divider(my="md"),
                
                dmc.Text(
                    "系统信息",
                    size="sm",
                    fw=600,
                    c="dimmed",
                    mb="xs"
                ),
                
                # 系统状态卡片
                dmc.Paper(
                    children=[
                        dmc.Stack(
                            gap="xs",
                            children=[
                                dmc.Group(
                                    justify="space-between",
                                    children=[
                                        dmc.Text("系统状态", size="sm", fw=500),
                                        DashIconify(icon="tabler:circle-check", width=16, color="green")
                                    ]
                                ),
                                dmc.Text("运行正常", size="xs", c="dimmed"),
                                dmc.Progress(value=85, size="xs", color="green")
                            ]
                        )
                    ],
                    p="sm",
                    radius="md",
                    withBorder=True
                )
            ]
        )
    
    def _create_default_content(self) -> dmc.Container:
        """创建默认内容"""
        return dmc.Container(
            children=[
                dmc.Title("欢迎使用A股数据可视化平台", order=1, mb="lg"),
                dmc.Text("现代化的股票数据分析和可视化平台", size="lg", c="dimmed")
            ],
            size="xl"
        )
