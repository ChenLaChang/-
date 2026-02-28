from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                           QLabel, QComboBox, QPushButton, QTextEdit, QLineEdit, 
                           QCheckBox, QStatusBar, QSplitter, QFileDialog, QGroupBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QPalette, QColor, QFont
import serial
import serial.tools.list_ports
import sys
import time
import json
import os

class SerialThread(QThread):
    data_received = pyqtSignal(str)
    connection_lost = pyqtSignal()
    
    def __init__(self, serial_port):
        super().__init__()
        self.serial_port = serial_port
        self.running = True
    
    def run(self):
        while self.running:
            if self.serial_port and self.serial_port.is_open:
                try:
                    # 读取所有可用数据
                    data = self.serial_port.read_all()
                    if data:
                        try:
                            decoded_data = data.decode('utf-8', errors='replace')
                            # 按行分割数据，确保每条数据都有时间戳
                            # 处理所有可能的换行符格式：\r\n, \n, \r
                            
                            # 统一处理所有换行符
                            normalized_data = decoded_data.replace('\r\n', '\n').replace('\r', '\n')
                            # 分割后过滤掉空行
                            lines = [line for line in normalized_data.split('\n') if line.strip()]
                            for line in lines:
                                # 只发送非空行，确保每条数据都有时间戳
                                self.data_received.emit(line.strip())
                        except Exception:
                            pass
                except serial.SerialException:
                    # 关闭串口
                    try:
                        if self.serial_port and self.serial_port.is_open:
                            self.serial_port.close()
                    except Exception:
                        pass
                    self.connection_lost.emit()
                    break
                except Exception:
                    pass
            # 添加小延迟，避免CPU使用率过高
            self.msleep(10)
    
    def stop(self):
        self.running = False
        self.wait()

class ReconnectThread(QThread):
    reconnected = pyqtSignal()
    
    def __init__(self, port, baudrate):
        super().__init__()
        self.port = port
        self.baudrate = baudrate
        self.running = True
    
    def run(self):
        while self.running:
            try:
                self.serial_port = serial.Serial(
                    port=self.port,
                    baudrate=self.baudrate,
                    timeout=1
                )
                if self.serial_port.is_open:
                    self.reconnected.emit()
                    break
            except Exception:
                pass
            # 检查是否应该停止
            if not self.running:
                break
            self.msleep(2000)  # 2秒后重试
    
    def stop(self):
        self.running = False
        self.wait()

class SerialTool(QMainWindow):
    def get_button_style(self, bg_color, hover_factor=0.8):
        """获取按钮样式"""
        hover_color = f"#{int(bg_color.red()*hover_factor):02x}{int(bg_color.green()*hover_factor):02x}{int(bg_color.blue()*hover_factor):02x}"
        return f"""
            QPushButton {{ 
                background-color: {bg_color.name()}; 
                color: {self.text_color.name() if bg_color != self.accent_color else "white"}; 
                border: none; 
                border-radius: 6px; 
                padding: 6px 14px; 
                min-height: 30px;
            }}
            QPushButton:hover {{ 
                background-color: {hover_color}; 
            }}
        """
    
    def get_group_box_style(self, min_height=200):
        """获取分组框样式"""
        return f"""
            QGroupBox {{ 
                background-color: {self.white.name()}; 
                border: none; 
                border-radius: 8px; 
                padding: 50px 12px 12px 12px; /* 为标题预留更多垂直空间 */
                margin: 0;
                min-height: {min_height}px;
            }}
            QGroupBox::title {{ 
                subcontrol-origin: margin; 
                left: 10px; 
                padding: 20px 3px 20px 3px; /* 增加标题的垂直内边距 */
                color: {self.text_color.name()}; 
                font-size: 18px; /* 确保字体大小合适 */
                font-weight: bold;
            }}
        """
    
    def get_line_edit_style(self):
        """获取行编辑框样式"""
        return f"""
            QLineEdit {{ 
                background-color: {self.bg_color.name()}; 
                border: none; 
                border-radius: 6px; 
                padding: 6px 10px; 
                color: {self.text_color.name()}; 
                min-height: 30px;
            }}
        """
    
    def get_combo_box_style(self):
        """获取组合框样式"""
        return f"""
            QComboBox {{ 
                background-color: {self.bg_color.name()}; 
                border: none; 
                border-radius: 6px; 
                padding: 4px 10px; 
                color: {self.text_color.name()}; 
            }}
            QComboBox::drop-down {{ 
                border: none; 
                width: 20px; 
            }}
        """
    
    def get_check_box_style(self):
        """获取复选框样式"""
        return f"""
            QCheckBox {{ 
                color: {self.text_color.name()}; 
            }}
            QCheckBox::indicator {{ 
                width: 18px; 
                height: 18px; 
            }}
            QCheckBox::indicator:checked {{ 
                background-color: {self.accent_color.name()}; 
                border-radius: 9px; 
            }}
        """
    
    def get_text_edit_style(self):
        """获取文本编辑框样式"""
        return f"""
            QTextEdit {{ 
                background-color: {self.bg_color.name()}; 
                border: none; 
                border-radius: 8px; 
                padding: 10px; 
                color: {self.text_color.name()}; 
                min-height: 400px;
                min-width: 500px;
            }}
        """
    
    def get_splitter_style(self):
        """获取分割器样式"""
        return """
            QSplitter::handle {
                background-color: #e0e0e0;
                width: 4px;
            }
            QSplitter::handle:hover {
                background-color: #007aff;
            }
        """
    
    def find_all_matches(self, content, search_text):
        """查找所有匹配项的位置"""
        lower_content = content.lower()
        lower_search = search_text.lower()
        search_len = len(lower_search)
        matches = []
        pos = 0
        while True:
            pos = lower_content.find(lower_search, pos)
            if pos == -1:
                break
            matches.append(pos)
            pos += search_len
        return matches
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("串口工具")
        self.setGeometry(100, 100, 800, 600)
        
        # 设置iOS风格的颜色
        self.bg_color = QColor(242, 242, 247)  # iOS背景色
        self.accent_color = QColor(0, 122, 255)  # iOS蓝色
        self.text_color = QColor(0, 0, 0)
        self.secondary_text = QColor(142, 142, 147)
        self.border_color = QColor(198, 198, 200)
        self.white = QColor(255, 255, 255)
        
        # 设置主窗口背景
        self.setStyleSheet(f"QMainWindow {{ background-color: {self.bg_color.name()}; }}")
        
        # 初始化变量
        self.serial_port = None
        self.connected = False
        self.auto_reconnect = False
        self.serial_thread = None
        self.reconnect_thread = None
        # 默认保存路径 - 使用用户的文档目录，更安全
        self.log_save_path = os.path.join(os.path.expanduser("~"), "Documents")
        # 确保目录存在
        if not os.path.exists(self.log_save_path):
            try:
                os.makedirs(self.log_save_path)
            except Exception:
                # 如果创建失败，使用当前目录
                self.log_save_path = "."
        # 配置文件路径
        self.config_file = "serial_tool_config.json"
        # 加载配置
        self.load_config()
        
        # 创建主布局 - 使用QSplitter实现左右分割
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(5)
        
        # 创建左侧面板容器（包含折叠按钮和控制面板）
        self.left_container = QWidget()
        left_container_layout = QVBoxLayout(self.left_container)
        left_container_layout.setContentsMargins(0, 0, 0, 0)
        left_container_layout.setSpacing(0)
        
        # 添加折叠/展开按钮
        self.collapse_button = QPushButton("<<")
        self.collapse_button.setFont(QFont("SF Pro", 10, QFont.Bold))
        self.collapse_button.setStyleSheet(f"""
            QPushButton {{ 
                background-color: {self.accent_color.name()}; 
                color: white; 
                border: none; 
                border-radius: 6px; 
                padding: 4px 8px; 
                min-width: 30px;
            }}
            QPushButton:hover {{ 
                background-color: #{int(self.accent_color.red()*0.8):02x}{int(self.accent_color.green()*0.8):02x}{int(self.accent_color.blue()*0.8):02x}; 
            }}
        """)
        self.collapse_button.clicked.connect(self.toggle_left_panel)
        left_container_layout.addWidget(self.collapse_button, 0, Qt.AlignRight)
        
        # 创建左侧控制面板
        self.create_left_panel()
        left_container_layout.addWidget(self.left_panel)
        
        # 创建右侧显示区域
        self.create_right_panel()
        
        # 创建QSplitter
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #e0e0e0;
                width: 4px;
            }
            QSplitter::handle:hover {
                background-color: #007aff;
            }
        """)
        
        # 将面板添加到splitter
        self.splitter.addWidget(self.left_container)
        self.splitter.addWidget(self.right_panel)
        
        # 设置左侧面板的初始宽度
        self.splitter.setSizes([320, 500])
        
        # 设置最小宽度，确保左侧栏可以完全折叠
        self.left_container.setMinimumWidth(30)  # 保留折叠按钮的宽度
        self.right_panel.setMinimumWidth(200)
        
        # 添加splitter到主布局
        self.main_layout.addWidget(self.splitter)
        
        # 创建状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_label = QLabel("就绪")
        self.status_bar.addWidget(self.status_label)
        
        # 初始化串口列表
        self.refresh_ports()
        
    def create_left_panel(self):
        """创建左侧控制面板"""
        
        # 创建左侧面板容器
        self.left_panel = QWidget()
        left_layout = QVBoxLayout(self.left_panel)
        left_layout.setContentsMargins(10, 10, 10, 10)
        left_layout.setSpacing(10)
        
        # 串口设置区域
        self.setting_group = QGroupBox("串口设置")
        self.setting_group.setFont(QFont("SF Pro", 16, QFont.Bold))
        self.setting_group.setStyleSheet(self.get_group_box_style(300))
        
        # 创建串口设置布局
        setting_layout = QVBoxLayout()
        setting_layout.setContentsMargins(0, 10, 0, 0)
        setting_layout.setSpacing(15)
        
        # 串口选择
        port_layout = QHBoxLayout()
        port_layout.setAlignment(Qt.AlignLeft)
        port_label = QLabel("串口:")
        port_label.setFont(QFont("SF Pro", 11))
        port_label.setStyleSheet(f"QLabel {{ color: {self.secondary_text.name()}; }}")
        port_layout.addWidget(port_label)
        
        self.port_combo = QComboBox()
        self.port_combo.setFont(QFont("SF Pro", 11))
        self.port_combo.setMinimumWidth(100)
        self.port_combo.setStyleSheet(self.get_combo_box_style())
        port_layout.addWidget(self.port_combo)
        setting_layout.addLayout(port_layout)
        
        # 波特率选择
        baud_layout = QHBoxLayout()
        baud_layout.setAlignment(Qt.AlignLeft)
        baud_label = QLabel("波特率:")
        baud_label.setFont(QFont("SF Pro", 11))
        baud_label.setStyleSheet(f"QLabel {{ color: {self.secondary_text.name()}; }}")
        baud_layout.addWidget(baud_label)
        
        self.baud_combo = QComboBox()
        self.baud_combo.setFont(QFont("SF Pro", 11))
        self.baud_combo.addItems(["9600", "115200", "57600", "38400"])
        self.baud_combo.setCurrentText("115200")
        self.baud_combo.setMinimumWidth(70)
        self.baud_combo.setStyleSheet(self.get_combo_box_style())
        baud_layout.addWidget(self.baud_combo)
        setting_layout.addLayout(baud_layout)
        
        # 选项
        options_layout = QVBoxLayout()
        
        # 自动重连选项
        self.reconnect_check = QCheckBox("自动重连")
        self.reconnect_check.setFont(QFont("SF Pro", 11))
        self.reconnect_check.setStyleSheet(self.get_check_box_style())
        options_layout.addWidget(self.reconnect_check)
        
        # 时间戳显示选项
        self.timestamp_check = QCheckBox("显示时间戳")
        self.timestamp_check.setFont(QFont("SF Pro", 11))
        self.timestamp_check.setChecked(True)  # 默认开启
        self.timestamp_check.setStyleSheet(self.get_check_box_style())
        options_layout.addWidget(self.timestamp_check)
        setting_layout.addLayout(options_layout)
        
        # 按钮
        buttons_layout = QVBoxLayout()
        buttons_layout.setSpacing(8)
        
        # 刷新串口按钮
        refresh_button = QPushButton("刷新串口")
        refresh_button.setFont(QFont("SF Pro", 11))
        refresh_button.setStyleSheet(self.get_button_style(self.bg_color, 0.9))
        refresh_button.clicked.connect(self.refresh_ports)
        buttons_layout.addWidget(refresh_button)
        
        # 连接/断开按钮
        self.connect_button = QPushButton("连接")
        self.connect_button.setFont(QFont("SF Pro", 11, QFont.Bold))
        self.connect_button.setStyleSheet(self.get_button_style(self.accent_color))
        self.connect_button.clicked.connect(self.toggle_connection)
        buttons_layout.addWidget(self.connect_button)
        setting_layout.addLayout(buttons_layout)
        
        # 设置串口设置布局
        self.setting_group.setLayout(setting_layout)
        left_layout.addWidget(self.setting_group)
        
        # 发送数据区域
        self.send_group = QGroupBox("发送数据")
        self.send_group.setFont(QFont("SF Pro", 16, QFont.Bold))
        self.send_group.setStyleSheet(self.get_group_box_style(200))
        
        # 创建发送数据布局
        send_layout = QVBoxLayout()
        send_layout.setContentsMargins(0, 10, 0, 10)
        send_layout.setSpacing(12)
        
        self.send_line = QLineEdit()
        self.send_line.setFont(QFont("SF Pro", 11))
        self.send_line.setStyleSheet(self.get_line_edit_style())
        self.send_line.returnPressed.connect(self.send_data)
        send_layout.addWidget(self.send_line)
        
        send_button = QPushButton("发送")
        send_button.setFont(QFont("SF Pro", 11, QFont.Bold))
        send_button.setStyleSheet(self.get_button_style(self.accent_color))
        send_button.clicked.connect(self.send_data)
        send_layout.addWidget(send_button)
        
        # 设置发送数据布局
        self.send_group.setLayout(send_layout)
        left_layout.addWidget(self.send_group)
        
        # 日志控制区域
        self.log_control_group = QGroupBox("日志控制")
        self.log_control_group.setFont(QFont("SF Pro", 16, QFont.Bold))
        self.log_control_group.setStyleSheet(self.get_group_box_style(230))
        
        # 创建日志控制布局
        log_control_layout = QVBoxLayout()
        log_control_layout.setContentsMargins(0, 10, 0, 0)
        log_control_layout.setSpacing(10)
        
        # 清除显示按钮
        clear_button = QPushButton("清除显示")
        clear_button.setFont(QFont("SF Pro", 11))
        clear_button.setStyleSheet(self.get_button_style(self.bg_color, 0.9))
        clear_button.clicked.connect(self.clear_display)
        log_control_layout.addWidget(clear_button)
        
        # 保存log按钮
        save_button = QPushButton("保存log")
        save_button.setFont(QFont("SF Pro", 11))
        save_button.setStyleSheet(self.get_button_style(self.accent_color))
        save_button.clicked.connect(self.save_log)
        log_control_layout.addWidget(save_button)
        
        # 路径配置按钮
        path_button = QPushButton("配置路径")
        path_button.setFont(QFont("SF Pro", 11))
        path_button.setStyleSheet(self.get_button_style(self.bg_color, 0.9))
        path_button.clicked.connect(self.configure_path)
        log_control_layout.addWidget(path_button)
        
        # 设置日志控制布局
        self.log_control_group.setLayout(log_control_layout)
        left_layout.addWidget(self.log_control_group)
        
        # 添加拉伸空间
        left_layout.addStretch()
        
        # 为自动重连复选框添加状态变化处理
        self.reconnect_check.stateChanged.connect(self.on_reconnect_check_changed)
        # 设置自动重连状态
        self.reconnect_check.setChecked(self.auto_reconnect)
        # 设置时间戳状态
        self.timestamp_check.setChecked(self.timestamp_value)
    
    def create_right_panel(self):
        """创建右侧显示区域"""
        
        # 创建右侧面板容器
        self.right_panel = QWidget()
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(15)
        
        # 数据显示区域
        self.display_group = QGroupBox("日志显示")
        self.display_group.setFont(QFont("SF Pro", 14, QFont.Bold))
        self.display_group.setStyleSheet(self.get_group_box_style(450))
        
        # 创建数据显示布局
        display_layout = QVBoxLayout()
        display_layout.setContentsMargins(0, 10, 0, 0)
        display_layout.setSpacing(10)
        
        # 搜索区域
        search_layout = QHBoxLayout()
        search_layout.setSpacing(8)
        
        # 搜索输入框
        self.search_input = QLineEdit()
        self.search_input.setFont(QFont("SF Pro", 11))
        self.search_input.setPlaceholderText("搜索日志...")
        self.search_input.setStyleSheet(self.get_line_edit_style())
        # 按Enter键执行搜索下一个
        self.search_input.returnPressed.connect(self.search_next)
        search_layout.addWidget(self.search_input)
        
        # 搜索上一个按钮
        prev_button = QPushButton("上一个")
        prev_button.setFont(QFont("SF Pro", 11))
        prev_button.setStyleSheet(self.get_button_style(self.bg_color, 0.9))
        prev_button.clicked.connect(self.search_prev)
        search_layout.addWidget(prev_button)
        
        # 搜索下一个按钮
        next_button = QPushButton("下一个")
        next_button.setFont(QFont("SF Pro", 11))
        next_button.setStyleSheet(self.get_button_style(self.accent_color))
        next_button.clicked.connect(self.search_next)
        search_layout.addWidget(next_button)
        
        # 清除搜索按钮
        clear_search_button = QPushButton("清除")
        clear_search_button.setFont(QFont("SF Pro", 11))
        clear_search_button.setStyleSheet(self.get_button_style(self.bg_color, 0.9))
        clear_search_button.clicked.connect(self.clear_search)
        search_layout.addWidget(clear_search_button)
        
        # 添加搜索区域到布局
        display_layout.addLayout(search_layout)
        
        # 文本显示区域
        self.text_edit = QTextEdit()
        self.text_edit.setFont(QFont("SF Pro", 13))
        self.text_edit.setStyleSheet(self.get_text_edit_style())
        self.text_edit.setReadOnly(True)
        # 为文本编辑框安装事件过滤器，处理键盘事件
        self.text_edit.installEventFilter(self)
        display_layout.addWidget(self.text_edit)
        
        # 设置数据显示布局
        self.display_group.setLayout(display_layout)
        right_layout.addWidget(self.display_group)
    
    def refresh_ports(self):
        """刷新可用串口列表"""
        try:
            ports = serial.tools.list_ports.comports()
            port_list = [port.device for port in ports]
            self.port_combo.clear()
            self.port_combo.addItems(port_list)
            if port_list:
                # 如果有上次连接的串口，优先选择它
                if self.last_port and self.last_port in port_list:
                    self.port_combo.setCurrentText(self.last_port)
                else:
                    self.port_combo.setCurrentIndex(0)
            self.status_label.setText(f"发现 {len(port_list)} 个串口")
        except Exception as e:
            self.status_label.setText("刷新串口失败")
    
    def toggle_connection(self):
        """切换连接状态"""
        if self.connected:
            self.disconnect()
        else:
            self.connect()
    
    def connect(self):
        """连接串口"""
        port = self.port_combo.currentText()
        baudrate = int(self.baud_combo.currentText())
        
        if not port:
            self.status_label.setText("请选择串口")
            return
        
        try:
            self.serial_port = serial.Serial(
                port=port,
                baudrate=baudrate,
                timeout=1
            )
            self.connected = True
            self.connect_button.setText("断开")
            # 断开按钮使用红色
            disconnect_color = QColor(255, 59, 48)  # iOS红色
            self.connect_button.setStyleSheet(self.get_button_style(disconnect_color))
            self.status_label.setText(f"已连接到 {port} (波特率: {baudrate})")
            self.auto_reconnect = self.reconnect_check.isChecked()
            
            # 保存当前连接的串口到配置文件
            self.save_config(port)
            
            # 启动串口监听线程
            self.serial_thread = SerialThread(self.serial_port)
            self.serial_thread.data_received.connect(self.update_display)
            self.serial_thread.connection_lost.connect(self.handle_disconnect)
            self.serial_thread.start()
            
        except Exception as e:
            self.status_label.setText(f"连接失败: {str(e)}")
    
    def disconnect(self):
        """断开串口"""
        try:
            # 停止串口线程
            if self.serial_thread:
                self.serial_thread.stop()
                self.serial_thread = None
            
            # 停止重连线程
            if self.reconnect_thread:
                self.reconnect_thread.stop()
                self.reconnect_thread = None
            
            # 关闭串口
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()
            
            self.connected = False
            self.connect_button.setText("连接")
            self.connect_button.setStyleSheet(self.get_button_style(self.accent_color))
            self.status_label.setText("已断开连接")
            
        except Exception as e:
            self.status_label.setText(f"断开失败: {str(e)}")
    
    def handle_disconnect(self):
        """处理连接断开"""
        self.connected = False
        self.connect_button.setText("连接")
        self.connect_button.setStyleSheet(f"""
            QPushButton {{ 
                background-color: {self.accent_color.name()}; 
                color: white; 
                border: none; 
                border-radius: 8px; 
                padding: 6px 16px; 
            }}
            QPushButton:hover {{ 
                background-color: #{int(self.accent_color.red()*0.8):02x}{int(self.accent_color.green()*0.8):02x}{int(self.accent_color.blue()*0.8):02x}; 
            }}
        """)
        self.status_label.setText("连接已断开")
        
        # 自动重连
        if self.auto_reconnect:
            self.status_label.setText("尝试自动重连...")
            self.reconnect_thread = ReconnectThread(
                self.port_combo.currentText(),
                int(self.baud_combo.currentText())
            )
            self.reconnect_thread.reconnected.connect(self.on_reconnected)
            self.reconnect_thread.start()
    
    def on_reconnected(self):
        """处理重连成功"""
        if self.reconnect_thread:
            self.serial_port = self.reconnect_thread.serial_port
            self.connected = True
            self.connect_button.setText("断开")
            # 断开按钮使用红色
            disconnect_color = QColor(255, 59, 48)  # iOS红色
            self.connect_button.setStyleSheet(self.get_button_style(disconnect_color))
            self.status_label.setText(f"已自动重连到 {self.port_combo.currentText()}")
            
            # 启动串口监听线程
            self.serial_thread = SerialThread(self.serial_port)
            self.serial_thread.data_received.connect(self.update_display)
            self.serial_thread.connection_lost.connect(self.handle_disconnect)
            self.serial_thread.start()
            
            # 停止重连线程
            self.reconnect_thread.stop()
            self.reconnect_thread = None
    
    def send_data(self):
        """发送数据"""
        data = self.send_line.text()
        if not data:
            return
        
        if not self.connected or not self.serial_port or not self.serial_port.is_open:
            self.status_label.setText("请先连接串口")
            return
        
        try:
            self.serial_port.write((data + '\n').encode('utf-8'))
            self.update_display(f"发送: {data}")
            self.send_line.clear()
        except Exception as e:
            self.status_label.setText(f"发送失败: {str(e)}")
    
    def update_display(self, text):
        """更新显示"""
        # 检查是否需要添加时间戳
        if self.timestamp_check.isChecked():
            # 添加毫秒级时间戳
            timestamp = time.strftime("%H:%M:%S") + "." + f"{int(time.time()*1000)%1000:03d}"
            display_text = f"[{timestamp}] {text}"
        else:
            display_text = text
        
        # 检查当前是否在底部
        scrollbar = self.text_edit.verticalScrollBar()
        # 考虑滚动条的最大值可能会因为新内容而变化，所以使用一个阈值
        # 当滚动条位置接近最大值时（差值小于10），认为用户希望看到最新内容
        at_bottom = (scrollbar.maximum() - scrollbar.value()) < 10
        
        # 添加新内容
        self.text_edit.append(display_text)
        
        # 只有当用户在底部时才自动滚动
        if at_bottom:
            self.text_edit.ensureCursorVisible()
            scrollbar.setValue(scrollbar.maximum())
    
    def clear_display(self):
        """清除显示"""
        self.text_edit.clear()
    
    def save_log(self):
        """保存log到文件"""

        
        # 获取当前文本内容
        log_content = self.text_edit.toPlainText()
        if not log_content:
            self.status_label.setText("没有内容可保存")
            return
        
        # 生成默认文件名
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        default_filename = f"serial_log_{timestamp}.txt"
        
        # 打开文件保存对话框
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存Log文件",
            os.path.join(self.log_save_path, default_filename),
            "文本文件 (*.txt);;所有文件 (*)"
        )
        
        if file_path:
            try:
                # 确保目标目录存在
                dir_path = os.path.dirname(file_path)
                if not os.path.exists(dir_path):
                    try:
                        os.makedirs(dir_path)
                    except Exception as dir_error:
                        self.status_label.setText(f"创建目录失败: {str(dir_error)}")
                        return
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(log_content)
                self.status_label.setText(f"Log已保存到: {file_path}")
                # 更新默认保存路径
                self.log_save_path = os.path.dirname(file_path)
            except Exception as e:
                self.status_label.setText(f"保存失败: {str(e)}")
                # 尝试保存到文档目录作为备选方案
                try:
                    backup_path = os.path.join(os.path.expanduser("~"), "Documents", default_filename)
                    with open(backup_path, 'w', encoding='utf-8') as f:
                        f.write(log_content)
                    self.status_label.setText(f"保存失败，但已保存到备用位置: {backup_path}")
                except Exception:
                    pass
    
    def configure_path(self):
        """配置保存路径"""

        
        # 打开文件夹选择对话框
        directory = QFileDialog.getExistingDirectory(
            self,
            "选择保存路径",
            self.log_save_path
        )
        
        if directory:
            self.log_save_path = directory
            self.status_label.setText(f"保存路径已设置为: {directory}")
    
    def on_reconnect_check_changed(self, state):
        """处理自动重连选项状态变化"""
        self.auto_reconnect = state == 2  # Qt.Checked is 2
    
    def toggle_left_panel(self):
        """切换左侧面板的折叠/展开状态"""
        current_size = self.splitter.sizes()[0]
        if current_size > 50:
            # 折叠左侧面板
            total_width = sum(self.splitter.sizes())
            self.splitter.setSizes([30, total_width - 30])  # 只保留折叠按钮的宽度
            self.collapse_button.setText(">>")
            # 隐藏左侧面板内容
            self.left_panel.setVisible(False)
        else:
            # 展开左侧面板
            total_width = sum(self.splitter.sizes())
            left_width = 320
            right_width = total_width - left_width
            if right_width < 200:  # 确保右侧面板至少有200px
                left_width = total_width - 200
                right_width = 200
            self.splitter.setSizes([left_width, right_width])
            self.collapse_button.setText("<<")
            # 显示左侧面板内容
            self.left_panel.setVisible(True)
    
    def load_config(self):
        """加载配置文件"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                # 加载上次连接的串口
                if 'last_port' in config:
                    self.last_port = config['last_port']
                else:
                    self.last_port = None
                # 加载其他配置
                if 'log_save_path' in config:
                    self.log_save_path = config['log_save_path']
                if 'auto_reconnect' in config:
                    self.auto_reconnect = config['auto_reconnect']
                if 'timestamp' in config:
                    self.timestamp_value = config['timestamp']
                else:
                    self.timestamp_value = True
            except Exception as e:
                print(f"加载配置失败: {str(e)}")
                self.last_port = None
                self.timestamp_value = True
        else:
            self.last_port = None
            self.timestamp_value = True
    
    def save_config(self, port):
        """保存配置文件"""
        try:
            config = {
                'last_port': port,
                'log_save_path': self.log_save_path,
                'auto_reconnect': self.auto_reconnect,
                'timestamp': self.timestamp_check.isChecked()
            }
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            print(f"保存配置失败: {str(e)}")
    
    def eventFilter(self, obj, event):
        """事件过滤器，处理键盘事件"""
        if obj == self.text_edit and event.type() == event.KeyPress:
            if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
                # 按Enter键时滚动到最新日志
                self.text_edit.ensureCursorVisible()
                scrollbar = self.text_edit.verticalScrollBar()
                scrollbar.setValue(scrollbar.maximum())
                return True
        return super().eventFilter(obj, event)
    
    def search_next(self):
        """搜索下一个匹配项"""
        search_text = self.search_input.text().strip()
        if not search_text:
            return
        
        try:
            # 获取当前文本内容
            content = self.text_edit.toPlainText()
            
            # 查找匹配位置（不区分大小写）
            current_cursor = self.text_edit.textCursor()
            current_pos = current_cursor.position()
            
            # 转换为小写进行比较
            lower_content = content.lower()
            lower_search = search_text.lower()
            search_len = len(lower_search)
            
            # 从当前位置之后开始搜索
            # 收集所有匹配项的位置
            matches = []
            pos = 0
            while True:
                pos = lower_content.find(lower_search, pos)
                if pos == -1:
                    break
                matches.append(pos)
                pos += search_len
            
            # 找到当前位置之后的第一个匹配项
            next_pos = -1
            for match_pos in matches:
                if match_pos > current_pos:
                    next_pos = match_pos
                    break
            
            if next_pos == -1 and matches:
                # 如果没找到，使用第一个匹配项
                next_pos = matches[0]
            
            if next_pos != -1:
                # 创建新的光标并定位到匹配位置
                cursor = self.text_edit.textCursor()
                cursor.setPosition(next_pos)
                cursor.setPosition(next_pos + len(search_text), cursor.KeepAnchor)
                self.text_edit.setTextCursor(cursor)
                
                # 确保找到的文本可见
                self.text_edit.ensureCursorVisible()
                self.status_label.setText(f"找到匹配: {search_text}")
            else:
                self.status_label.setText(f"未找到: {search_text}")
        except Exception as e:
            # 捕获异常，避免搜索操作导致程序崩溃
            self.status_label.setText(f"搜索错误: {str(e)}")
    
    def search_prev(self):
        """搜索上一个匹配项"""
        search_text = self.search_input.text().strip()
        if not search_text:
            return
        
        try:
            # 获取当前文本内容
            content = self.text_edit.toPlainText()
            if not content:
                self.status_label.setText(f"未找到: {search_text}")
                return
            
            # 转换为小写进行比较
            lower_content = content.lower()
            lower_search = search_text.lower()
            search_len = len(lower_search)
            
            # 收集所有匹配项的位置
            all_matches = []
            pos = 0
            while True:
                pos = lower_content.find(lower_search, pos)
                if pos == -1:
                    break
                all_matches.append(pos)
                pos += search_len
            
            if not all_matches:
                self.status_label.setText(f"未找到: {search_text}")
                return
            
            # 获取当前光标位置
            current_cursor = self.text_edit.textCursor()
            current_pos = current_cursor.position()
            
            # 找到当前位置在匹配项列表中的位置
            current_index = -1
            for i, match_pos in enumerate(all_matches):
                if match_pos <= current_pos:
                    current_index = i
                else:
                    break
            
            # 确定上一个匹配项的索引
            if current_index == -1:
                # 如果当前位置在第一个匹配项之前，使用最后一个匹配项
                prev_index = len(all_matches) - 1
            elif current_index == 0:
                # 如果当前位置在第一个匹配项，循环到最后一个匹配项
                prev_index = len(all_matches) - 1
            else:
                # 否则使用前一个匹配项
                prev_index = current_index - 1
            
            # 获取上一个匹配项的位置
            prev_pos = all_matches[prev_index]
            
            # 创建新的光标并定位到匹配位置
            cursor = self.text_edit.textCursor()
            cursor.setPosition(prev_pos)
            cursor.setPosition(prev_pos + len(search_text), cursor.KeepAnchor)
            self.text_edit.setTextCursor(cursor)
            
            # 确保找到的文本可见
            self.text_edit.ensureCursorVisible()
            self.status_label.setText(f"找到匹配: {search_text}")
        except Exception as e:
            # 捕获异常，避免搜索操作导致程序崩溃
            self.status_label.setText(f"搜索错误: {str(e)}")
    
    def clear_search(self):
        """清除搜索"""
        self.search_input.clear()
        # 清除选择
        cursor = self.text_edit.textCursor()
        cursor.clearSelection()
        self.text_edit.setTextCursor(cursor)
        self.status_label.setText("就绪")
    
    def closeEvent(self, event):
        """处理窗口关闭事件"""
        # 断开串口连接
        if self.connected:
            self.disconnect()
        # 停止所有线程
        if self.serial_thread:
            self.serial_thread.stop()
        if self.reconnect_thread:
            self.reconnect_thread.stop()
        event.accept()

if __name__ == "__main__":
    
    app = QApplication(sys.argv)
    # 设置全局样式
    app.setStyle("Fusion")
    
    # 应用全局样式
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(242, 242, 247))
    palette.setColor(QPalette.WindowText, QColor(0, 0, 0))
    palette.setColor(QPalette.Base, QColor(255, 255, 255))
    palette.setColor(QPalette.AlternateBase, QColor(242, 242, 247))
    palette.setColor(QPalette.ToolTipBase, QColor(255, 255, 255))
    palette.setColor(QPalette.ToolTipText, QColor(0, 0, 0))
    palette.setColor(QPalette.Text, QColor(0, 0, 0))
    palette.setColor(QPalette.Button, QColor(255, 255, 255))
    palette.setColor(QPalette.ButtonText, QColor(0, 0, 0))
    palette.setColor(QPalette.Highlight, QColor(0, 122, 255))
    palette.setColor(QPalette.HighlightedText, QColor(255, 255, 255))
    app.setPalette(palette)
    
    window = SerialTool()
    window.show()
    sys.exit(app.exec_())