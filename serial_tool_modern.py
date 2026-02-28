import tkinter as tk
from tkinter import ttk, messagebox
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
        
        # 设置iOS风格的颜色
        self.bg_color = "#f2f2f7"  # iOS背景色
        self.accent_color = "#007aff"  # iOS蓝色
        self.text_color = "#000000"
        self.secondary_text = "#8e8e93"
        self.border_color = "#c6c6c8"
        self.white = "#ffffff"
        
        # 设置窗口背景
        self.root.configure(bg=self.bg_color)
        
        self.serial_port = None
        self.connected = False
        self.auto_reconnect = False
        self.reconnect_thread = None
        self.stop_reconnect = threading.Event()
        self.lock = threading.Lock()
        
        # 创建主框架
        main_frame = self.create_frame(root, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 串口设置区域
        setting_frame = self.create_label_frame(main_frame, text="串口设置", padding=15)
        setting_frame.pack(fill=tk.X, pady=10)
        
        # 串口选择
        self.create_label(setting_frame, text="串口:", row=0, column=0, pady=8)
        self.port_var = tk.StringVar()
        self.port_combobox = self.create_combobox(setting_frame, textvariable=self.port_var, width=20, row=0, column=1, pady=8)
        
        # 波特率选择
        self.create_label(setting_frame, text="波特率:", row=0, column=2, pady=8, padx=10)
        self.baud_var = tk.StringVar(value="9600")
        self.baud_combobox = self.create_combobox(setting_frame, textvariable=self.baud_var, 
                                                 values=["9600", "115200", "57600", "38400"], 
                                                 width=10, row=0, column=3, pady=8)
        
        # 自动重连选项
        self.reconnect_var = tk.BooleanVar()
        self.create_checkbutton(setting_frame, text="自动重连", variable=self.reconnect_var, 
                              row=0, column=4, pady=8, padx=10)
        
        # 刷新串口按钮
        self.create_button(setting_frame, text="刷新串口", command=self.refresh_ports, 
                         row=0, column=5, pady=8, padx=5)
        
        # 连接/断开按钮
        self.connect_button = self.create_button(setting_frame, text="连接", command=self.toggle_connection, 
                                              primary=True, row=0, column=6, pady=8, padx=5)
        
        # 数据显示区域
        display_frame = self.create_label_frame(main_frame, text="数据显示", padding=15)
        display_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(display_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 数据显示文本框
        self.text_display = self.create_text(display_frame, wrap=tk.WORD, height=12, yscrollcommand=scrollbar.set)
        self.text_display.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        scrollbar.config(command=self.text_display.yview)
        
        # 数据显示控制按钮
        control_frame = self.create_frame(display_frame)
        control_frame.pack(fill=tk.X, pady=8)
        
        self.create_button(control_frame, text="清除显示", command=self.clear_display, 
                         side=tk.LEFT, padx=5)
        
        # 发送数据区域
        send_frame = self.create_label_frame(main_frame, text="发送数据", padding=15)
        send_frame.pack(fill=tk.X, pady=10)
        
        # 发送输入框
        self.send_var = tk.StringVar()
        self.send_entry = self.create_entry(send_frame, textvariable=self.send_var, width=50)
        self.send_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        # 绑定回车键发送
        self.send_entry.bind("<Return>", lambda event: self.send_data())
        
        # 发送按钮
        self.create_button(send_frame, text="发送", command=self.send_data, 
                         primary=True, side=tk.LEFT, padx=5)
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = self.create_label(root, textvariable=self.status_var, relief=tk.FLAT, 
                                     bg=self.white, fg=self.secondary_text, 
                                     font=("Segoe UI", 12), padx=10, pady=8)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X, padx=20, pady=(0, 20))
        
        # 初始化串口列表
        self.refresh_ports()
        
        # 启动串口监听线程
        self.receive_thread = threading.Thread(target=self.receive_data, daemon=True)
        self.receive_thread.start()
        
        # 窗口关闭事件处理
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def create_frame(self, parent, padding=0):
        """创建框架"""
        frame = tk.Frame(parent, bg=self.bg_color, padx=padding, pady=padding)
        return frame
    
    def create_label_frame(self, parent, text, padding=0):
        """创建标签框架"""
        frame = tk.LabelFrame(parent, text=text, bg=self.bg_color, 
                            fg=self.text_color, font=("Segoe UI", 13, "bold"),
                            padx=padding, pady=padding, bd=1, relief=tk.FLAT)
        return frame
    
    def create_label(self, parent, text=None, textvariable=None, row=None, column=None, 
                    pady=0, padx=0, side=None, bg=None, fg=None, font=None, relief=None):
        """创建标签"""
        label = tk.Label(parent, text=text, textvariable=textvariable,
                       bg=bg or self.bg_color, fg=fg or self.text_color,
                       font=font or ("Segoe UI", 12), relief=relief or tk.FLAT)
        if row is not None and column is not None:
            label.grid(row=row, column=column, sticky=tk.W, pady=pady, padx=padx)
        elif side is not None:
            label.pack(side=side, pady=pady, padx=padx)
        return label
    
    def create_entry(self, parent, textvariable=None, width=20, row=None, column=None, 
                    pady=0, padx=0, side=None):
        """创建输入框"""
        entry = tk.Entry(parent, textvariable=textvariable, width=width,
                       bg=self.white, fg=self.text_color, 
                       font=("Segoe UI", 12), relief=tk.FLAT, bd=1, 
                       highlightbackground=self.border_color, 
                       highlightcolor=self.accent_color, 
                       highlightthickness=1)
        if row is not None and column is not None:
            entry.grid(row=row, column=column, sticky=tk.W, pady=pady, padx=padx)
        elif side is not None:
            entry.pack(side=side, pady=pady, padx=padx)
        return entry
    
    def create_combobox(self, parent, textvariable=None, values=[], width=20, 
                       row=None, column=None, pady=0, padx=0):
        """创建组合框"""
        combobox = ttk.Combobox(parent, textvariable=textvariable, values=values, width=width)
        combobox.grid(row=row, column=column, sticky=tk.W, pady=pady, padx=padx)
        return combobox
    
    def create_button(self, parent, text, command, primary=False, row=None, column=None, 
                     pady=0, padx=0, side=None):
        """创建按钮"""
        if primary:
            bg = self.accent_color
            fg = self.white
            active_bg = "#0056b3"
        else:
            bg = self.white
            fg = self.text_color
            active_bg = "#f2f2f7"
        
        button = tk.Button(parent, text=text, command=command,
                         bg=bg, fg=fg, activebackground=active_bg,
                         font=("Segoe UI", 12, "bold" if primary else "normal"),
                         relief=tk.FLAT, bd=0, padx=12, pady=6)
        
        if row is not None and column is not None:
            button.grid(row=row, column=column, sticky=tk.W, pady=pady, padx=padx)
        elif side is not None:
            button.pack(side=side, pady=pady, padx=padx)
        return button
    
    def create_checkbutton(self, parent, text, variable, row=None, column=None, 
                         pady=0, padx=0):
        """创建复选框"""
        checkbutton = tk.Checkbutton(parent, text=text, variable=variable,
                                   bg=self.bg_color, fg=self.text_color,
                                   font=("Segoe UI", 12), relief=tk.FLAT, bd=0,
                                   selectcolor=self.accent_color)
        checkbutton.grid(row=row, column=column, sticky=tk.W, pady=pady, padx=padx)
        return checkbutton
    
    def create_text(self, parent, wrap=tk.WORD, height=10, yscrollcommand=None):
        """创建文本框"""
        text = tk.Text(parent, wrap=wrap, height=height, yscrollcommand=yscrollcommand,
                     bg=self.white, fg=self.text_color, font=("Segoe UI", 13),
                     relief=tk.FLAT, bd=0, 
                     highlightbackground=self.border_color, 
                     highlightcolor=self.accent_color, 
                     highlightthickness=1)
        return text
    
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
            messagebox.showerror("错误", f"刷新串口失败: {str(e)}")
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
            messagebox.showerror("错误", "请选择串口")
            return
        
        try:
            self.serial_port = serial.Serial(
                port=port,
                baudrate=baudrate,
                timeout=1
            )
            self.connected = True
            self.connect_button.config(text="断开", bg="#ff3b30", activebackground="#d32f2f")
            self.status_var.set(f"已连接到 {port} (波特率: {baudrate})")
            self.auto_reconnect = self.reconnect_var.get()
            
            # 停止之前的重连线程
            if self.reconnect_thread and self.reconnect_thread.is_alive():
                self.stop_reconnect.set()
                self.reconnect_thread.join()
                self.stop_reconnect.clear()
                
        except Exception as e:
            messagebox.showerror("错误", f"连接失败: {str(e)}")
            self.status_var.set("连接失败")
    
    def disconnect(self):
        """断开串口"""
        try:
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()
            self.connected = False
            self.connect_button.config(text="连接", bg=self.accent_color, activebackground="#0056b3")
            self.status_var.set("已断开连接")
            
            # 停止重连线程
            if self.reconnect_thread and self.reconnect_thread.is_alive():
                self.stop_reconnect.set()
                self.reconnect_thread.join()
                self.stop_reconnect.clear()
                
        except Exception as e:
            messagebox.showerror("错误", f"断开失败: {str(e)}")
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
                self.connect_button.config(text="断开", bg="#ff3b30", activebackground="#d32f2f")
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
            messagebox.showerror("错误", "请先连接串口")
            return
        
        try:
            self.serial_port.write((data + '\n').encode('utf-8'))
            # 线程安全地更新GUI
            self.root.after(0, lambda d=data: self.update_display(f"发送: {d}\n"))
            self.send_var.set("")
        except Exception as e:
            messagebox.showerror("错误", f"发送失败: {str(e)}")
    
    def update_display(self, text):
        """线程安全地更新显示"""
        self.text_display.insert(tk.END, text)
        self.text_display.see(tk.END)
    
    def handle_disconnect(self):
        """线程安全地处理断开连接"""
        self.connected = False
        self.connect_button.config(text="连接", bg=self.accent_color, activebackground="#0056b3")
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
    
    root = tk.Tk()
    app = SerialTool(root)
    root.mainloop()