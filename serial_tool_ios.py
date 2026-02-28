import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import serial
import serial.tools.list_ports
import threading
import time
import sys

class SerialTool:
    def __init__(self, root):
        self.root = root
        self.root.title("串口工具")
        self.root.geometry("600x450")
        
        # 设置ttkbootstrap主题为cosmo（现代扁平风格）
        self.style = ttk.Style(theme="cosmo")
        
        # 自定义颜色
        self.accent_color = "#007aff"  # iOS蓝色
        self.text_color = "#000000"
        self.bg_color = "#f8f9fa"
        
        # 配置自定义样式
        self.setup_styles()
        
        self.serial_port = None
        self.connected = False
        self.auto_reconnect = False
        self.reconnect_thread = None
        self.stop_reconnect = threading.Event()
        self.lock = threading.Lock()
        
        # 创建主框架
        main_frame = ttk.Frame(root, padding=20, bootstyle="light")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 串口设置区域
        setting_frame = ttk.LabelFrame(main_frame, text="串口设置", padding=15, bootstyle="light")
        setting_frame.pack(fill=tk.X, pady=10)
        
        # 串口选择
        ttk.Label(setting_frame, text="串口:", bootstyle="secondary").grid(row=0, column=0, sticky=tk.W, pady=8)
        self.port_var = tk.StringVar()
        self.port_combobox = ttk.Combobox(setting_frame, textvariable=self.port_var, width=20, bootstyle="light")
        self.port_combobox.grid(row=0, column=1, sticky=tk.W, pady=8)
        
        # 波特率选择
        ttk.Label(setting_frame, text="波特率:", bootstyle="secondary").grid(row=0, column=2, sticky=tk.W, pady=8, padx=10)
        self.baud_var = tk.StringVar(value="9600")
        self.baud_combobox = ttk.Combobox(setting_frame, textvariable=self.baud_var, 
                                         values=["9600", "115200", "57600", "38400"], 
                                         width=10, bootstyle="light")
        self.baud_combobox.grid(row=0, column=3, sticky=tk.W, pady=8)
        
        # 自动重连选项
        self.reconnect_var = tk.BooleanVar()
        ttk.Checkbutton(setting_frame, text="自动重连", variable=self.reconnect_var, 
                       bootstyle="round-toggle").grid(row=0, column=4, sticky=tk.W, pady=8, padx=10)
        
        # 刷新串口按钮
        ttk.Button(setting_frame, text="刷新串口", command=self.refresh_ports, 
                  bootstyle="outline-secondary").grid(row=0, column=5, sticky=tk.W, pady=8, padx=5)
        
        # 连接/断开按钮
        self.connect_button = ttk.Button(setting_frame, text="连接", command=self.toggle_connection, 
                                       bootstyle="primary")
        self.connect_button.grid(row=0, column=6, sticky=tk.W, pady=8, padx=5)
        
        # 数据显示区域
        display_frame = ttk.LabelFrame(main_frame, text="数据显示", padding=15, bootstyle="light")
        display_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(display_frame, bootstyle="light")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 数据显示文本框
        self.text_display = tk.Text(display_frame, wrap=tk.WORD, height=12, yscrollcommand=scrollbar.set, 
                                  bg="#ffffff", fg=self.text_color, font=("Segoe UI", 13), 
                                  relief=tk.FLAT, borderwidth=0)
        self.text_display.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        scrollbar.config(command=self.text_display.yview)
        
        # 数据显示控制按钮
        control_frame = ttk.Frame(display_frame, bootstyle="light")
        control_frame.pack(fill=tk.X, pady=8)
        
        ttk.Button(control_frame, text="清除显示", command=self.clear_display, 
                  bootstyle="outline-secondary").pack(side=tk.LEFT, padx=5)
        
        # 发送数据区域
        send_frame = ttk.LabelFrame(main_frame, text="发送数据", padding=15, bootstyle="light")
        send_frame.pack(fill=tk.X, pady=10)
        
        # 发送输入框
        self.send_var = tk.StringVar()
        self.send_entry = ttk.Entry(send_frame, textvariable=self.send_var, width=50, bootstyle="light")
        self.send_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        # 绑定回车键发送
        self.send_entry.bind("<Return>", lambda event: self.send_data())
        
        # 发送按钮
        ttk.Button(send_frame, text="发送", command=self.send_data, 
                  bootstyle="primary").pack(side=tk.LEFT, padx=5)
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(root, textvariable=self.status_var, bootstyle="light")
        status_bar.pack(side=tk.BOTTOM, fill=tk.X, padx=20, pady=(0, 20))
        
        # 初始化串口列表
        self.refresh_ports()
        
        # 启动串口监听线程
        self.receive_thread = threading.Thread(target=self.receive_data, daemon=True)
        self.receive_thread.start()
        
        # 窗口关闭事件处理
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def setup_styles(self):
        """设置自定义样式"""
        # 配置按钮样式
        self.style.configure(".Primary.TButton", 
                          background=self.accent_color,
                          foreground="#ffffff",
                          font=("Segoe UI", 12, "semibold"),
                          padding=(10, 5))
        
        # 配置输入框样式
        self.style.configure(".Light.TEntry", 
                          background="#ffffff",
                          foreground=self.text_color,
                          font=("Segoe UI", 12),
                          padding=(8, 5))
        
        # 配置标签样式
        self.style.configure(".Secondary.TLabel", 
                          foreground="#6c757d",
                          font=("Segoe UI", 12))
        
        # 配置标签框架样式
        self.style.configure(".Light.TLabelframe.Label", 
                          foreground=self.text_color,
                          font=("Segoe UI", 13, "bold"))
    
    def refresh_ports(self):
        """刷新可用串口列表"""
        try:
            ports = serial.tools.list_ports.comports()
            port_list = [port.device for port in ports]
            self.port_combobox['values'] = port_list
            if port_list:
                self.port_var.set(port_list[0])
            self.status_var.set(f"发现 {len(port_list)} 个串口")
        except Exception as e:
            ttk.messagebox.showerror("错误", f"刷新串口失败: {str(e)}")
            self.status_var.set("刷新串口失败")
    
    def toggle_connection(self):
        """切换连接状态"""
        if self.connected:
            self.disconnect()
        else:
            self.connect()
    
    def connect(self):
        """连接串口"""
        port = self.port_var.get()
        baudrate = int(self.baud_var.get())
        
        if not port:
            ttk.messagebox.showerror("错误", "请选择串口")
            return
        
        try:
            self.serial_port = serial.Serial(
                port=port,
                baudrate=baudrate,
                timeout=1
            )
            self.connected = True
            self.connect_button.config(text="断开", bootstyle="danger")
            self.status_var.set(f"已连接到 {port} (波特率: {baudrate})")
            self.auto_reconnect = self.reconnect_var.get()
            
            # 停止之前的重连线程
            if self.reconnect_thread and self.reconnect_thread.is_alive():
                self.stop_reconnect.set()
                self.reconnect_thread.join()
                self.stop_reconnect.clear()
                
        except Exception as e:
            ttk.messagebox.showerror("错误", f"连接失败: {str(e)}")
            self.status_var.set("连接失败")
    
    def disconnect(self):
        """断开串口"""
        try:
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()
            self.connected = False
            self.connect_button.config(text="连接", bootstyle="primary")
            self.status_var.set("已断开连接")
            
            # 停止重连线程
            if self.reconnect_thread and self.reconnect_thread.is_alive():
                self.stop_reconnect.set()
                self.reconnect_thread.join()
                self.stop_reconnect.clear()
                
        except Exception as e:
            ttk.messagebox.showerror("错误", f"断开失败: {str(e)}")
            self.status_var.set("断开失败")
    
    def receive_data(self):
        """接收串口数据"""
        while True:
            if self.connected and self.serial_port and self.serial_port.is_open:
                try:
                    data = self.serial_port.readline()
                    if data:
                        try:
                            decoded_data = data.decode('utf-8', errors='replace').strip()
                            # 线程安全地更新GUI
                            self.root.after(0, lambda d=decoded_data: self.update_display(f"接收: {d}\n"))
                        except Exception as e:
                            pass
                except serial.SerialException:
                    # 线程安全地更新GUI
                    self.root.after(0, self.handle_disconnect)
                    
                    # 自动重连
                    if self.auto_reconnect:
                        self.root.after(0, lambda: self.status_var.set("尝试自动重连..."))
                        self.reconnect_thread = threading.Thread(target=self.auto_reconnect_task, daemon=True)
                        self.reconnect_thread.start()
                except Exception as e:
                    pass
            time.sleep(0.01)
    
    def auto_reconnect_task(self):
        """自动重连任务"""
        while not self.stop_reconnect.is_set():
            try:
                port = self.port_var.get()
                baudrate = int(self.baud_var.get())
                
                self.serial_port = serial.Serial(
                    port=port,
                    baudrate=baudrate,
                    timeout=1
                )
                self.connected = True
                self.connect_button.config(text="断开", bootstyle="danger")
                self.status_var.set(f"已自动重连到 {port}")
                break
            except Exception as e:
                time.sleep(2)  # 2秒后重试
                if self.stop_reconnect.is_set():
                    break
    
    def send_data(self):
        """发送数据"""
        data = self.send_var.get()
        if not data:
            return
        
        if not self.connected or not self.serial_port or not self.serial_port.is_open:
            ttk.messagebox.showerror("错误", "请先连接串口")
            return
        
        try:
            self.serial_port.write((data + '\n').encode('utf-8'))
            # 线程安全地更新GUI
            self.root.after(0, lambda d=data: self.update_display(f"发送: {d}\n"))
            self.send_var.set("")
        except Exception as e:
            ttk.messagebox.showerror("错误", f"发送失败: {str(e)}")
    
    def update_display(self, text):
        """线程安全地更新显示"""
        self.text_display.insert(tk.END, text)
        self.text_display.see(tk.END)
    
    def handle_disconnect(self):
        """线程安全地处理断开连接"""
        self.connected = False
        self.connect_button.config(text="连接", bootstyle="primary")
        self.status_var.set("连接已断开")
    
    def clear_display(self):
        """清除显示"""
        self.text_display.delete(1.0, tk.END)
    
    def on_closing(self):
        """处理窗口关闭事件"""
        # 断开串口连接
        if self.connected:
            self.disconnect()
        # 停止重连线程
        if self.reconnect_thread and self.reconnect_thread.is_alive():
            self.stop_reconnect.set()
            self.reconnect_thread.join(timeout=1)
        # 关闭窗口
        self.root.destroy()

if __name__ == "__main__":
    # 检查是否安装了pyserial
    try:
        import serial
    except ImportError:
        print("请安装pyserial库: pip install pyserial")
        sys.exit(1)
    
    # 检查是否安装了ttkbootstrap
    try:
        import ttkbootstrap
    except ImportError:
        print("请安装ttkbootstrap库: pip install ttkbootstrap")
        sys.exit(1)
    
    root = ttk.Window(themename="cosmo")
    app = SerialTool(root)
    root.mainloop()