import random
import tkinter as tk
from tkinter import font

class Game2048:
    def __init__(self, root):
        self.root = root
        self.root.title("2048 Game")
        self.root.geometry("500x600")
        self.root.resizable(False, False)
        self.root.configure(bg="#faf8ef")
        
        self.board = [[0 for _ in range(4)] for _ in range(4)]
        self.score = 0
        self.is_updating = False
        
        self.create_widgets()
        self.initialize_board()
        self.update_board()
        
        # 使用bind_all而不是bind，确保键盘事件正确捕获
        self.root.bind_all("<Key>", self.handle_key, add="+")
    
    def create_widgets(self):
        # 标题
        title_font = font.Font(family="Helvetica Neue", size=40, weight="bold")
        self.title_label = tk.Label(self.root, text="2048", font=title_font, bg="#faf8ef", fg="#776e65")
        self.title_label.pack(pady=(20, 10))
        
        # 分数
        score_font = font.Font(family="Helvetica Neue", size=18)
        self.score_frame = tk.Frame(self.root, bg="#faf8ef")
        self.score_frame.pack(pady=(0, 20))
        
        self.score_label = tk.Label(self.score_frame, text="Score: 0", font=score_font, bg="#faf8ef", fg="#776e65")
        self.score_label.pack()
        
        # 游戏板 - 使用Canvas实现双缓冲，减少闪烁
        self.board_frame = tk.Frame(self.root, bg="#bbada0", padx=10, pady=10)
        self.board_frame.pack()
        
        # 创建Canvas组件，大小为440x440（4个100x100的格子，每个格子有5px的间距）
        self.canvas = tk.Canvas(self.board_frame, width=440, height=440, bg="#bbada0", highlightthickness=0)
        self.canvas.pack()
        
        # 操作说明
        info_font = font.Font(family="Helvetica Neue", size=12)
        self.info_label = tk.Label(self.root, text="使用方向键或 W/A/S/D 移动方块", font=info_font, bg="#faf8ef", fg="#776e65")
        self.info_label.pack(pady=(30, 10))
    
    def initialize_board(self):
        self.add_random_tile()
        self.add_random_tile()
    
    def add_random_tile(self):
        empty_cells = [(i, j) for i in range(4) for j in range(4) if self.board[i][j] == 0]
        if empty_cells:
            i, j = random.choice(empty_cells)
            self.board[i][j] = 2 if random.random() < 0.9 else 4
    
    def update_board(self):
        colors = {
            0: ("#cdc1b4", "#cdc1b4"),
            2: ("#eee4da", "#776e65"),
            4: ("#ede0c8", "#776e65"),
            8: ("#f2b179", "#f9f6f2"),
            16: ("#f59563", "#f9f6f2"),
            32: ("#f67c5f", "#f9f6f2"),
            64: ("#f65e3b", "#f9f6f2"),
            128: ("#edcf72", "#f9f6f2"),
            256: ("#edcc61", "#f9f6f2"),
            512: ("#edc850", "#f9f6f2"),
            1024: ("#edc53f", "#f9f6f2"),
            2048: ("#edc22e", "#f9f6f2")
        }
        
        # 清除Canvas
        self.canvas.delete("all")
        
        # 绘制所有单元格
        for i in range(4):
            for j in range(4):
                value = self.board[i][j]
                bg_color, text_color = colors.get(value, ("#3c3a32", "#f9f6f2"))
                
                # 计算单元格位置和大小
                x1 = j * 110 + 5
                y1 = i * 110 + 5
                x2 = x1 + 100
                y2 = y1 + 100
                
                # 绘制单元格背景
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=bg_color, outline="")
                
                # 绘制单元格文本
                if value != 0:
                    # 根据值的大小调整字体大小
                    if value < 100:
                        font_size = 24
                    elif value < 1000:
                        font_size = 20
                    else:
                        font_size = 16
                    
                    # 计算文本位置，使其居中
                    text_x = (x1 + x2) / 2
                    text_y = (y1 + y2) / 2
                    
                    # 绘制文本
                    self.canvas.create_text(text_x, text_y, text=str(value), 
                                          font=("Helvetica Neue", font_size, "bold"), 
                                          fill=text_color)
        
        # 更新分数
        self.score_label.configure(text=f"Score: {self.score}")
    
    def move_left(self):
        moved = False
        for i in range(4):
            row = self.board[i]
            new_row = [num for num in row if num != 0]
            for j in range(len(new_row) - 1):
                if new_row[j] == new_row[j + 1]:
                    new_row[j] *= 2
                    self.score += new_row[j]
                    new_row[j + 1] = 0
                    moved = True
            new_row = [num for num in new_row if num != 0]
            new_row.extend([0] * (4 - len(new_row)))
            if new_row != row:
                self.board[i] = new_row
                moved = True
        return moved
    
    def move_right(self):
        for i in range(4):
            self.board[i].reverse()
        moved = self.move_left()
        for i in range(4):
            self.board[i].reverse()
        return moved
    
    def move_up(self):
        transposed = list(map(list, zip(*self.board)))
        moved = False
        for i in range(4):
            row = transposed[i]
            new_row = [num for num in row if num != 0]
            for j in range(len(new_row) - 1):
                if new_row[j] == new_row[j + 1]:
                    new_row[j] *= 2
                    self.score += new_row[j]
                    new_row[j + 1] = 0
                    moved = True
            new_row = [num for num in new_row if num != 0]
            new_row.extend([0] * (4 - len(new_row)))
            if new_row != row:
                transposed[i] = new_row
                moved = True
        for i in range(4):
            for j in range(4):
                self.board[j][i] = transposed[i][j]
        return moved
    
    def move_down(self):
        transposed = list(map(list, zip(*self.board)))
        moved = False
        for i in range(4):
            transposed[i].reverse()
            row = transposed[i]
            new_row = [num for num in row if num != 0]
            for j in range(len(new_row) - 1):
                if new_row[j] == new_row[j + 1]:
                    new_row[j] *= 2
                    self.score += new_row[j]
                    new_row[j + 1] = 0
                    moved = True
            new_row = [num for num in new_row if num != 0]
            new_row.extend([0] * (4 - len(new_row)))
            if new_row != row:
                transposed[i] = new_row
                moved = True
            transposed[i].reverse()
        for i in range(4):
            for j in range(4):
                self.board[j][i] = transposed[i][j]
        return moved
    
    def check_game_over(self):
        for i in range(4):
            for j in range(4):
                if self.board[i][j] == 0:
                    return False
        for i in range(4):
            for j in range(3):
                if self.board[i][j] == self.board[i][j + 1]:
                    return False
        for i in range(3):
            for j in range(4):
                if self.board[i][j] == self.board[i + 1][j]:
                    return False
        return True
    
    def check_win(self):
        for i in range(4):
            for j in range(4):
                if self.board[i][j] == 2048:
                    return True
        return False
    
    def handle_key(self, event):
        # 防止重复触发
        if self.is_updating:
            return
        
        self.is_updating = True
        try:
            moved = False
            key = event.keysym.lower()
            if key in ['w', 'up']:
                moved = self.move_up()
            elif key in ['s', 'down']:
                moved = self.move_down()
            elif key in ['a', 'left']:
                moved = self.move_left()
            elif key in ['d', 'right']:
                moved = self.move_right()
            
            if moved:
                self.add_random_tile()
                # 延迟更新，让系统有时间处理事件
                self.root.after(10, self.update_board)
                
                # 延迟检查游戏状态，确保界面更新完成
                self.root.after(50, self.check_game_status)
        finally:
            self.is_updating = False
    
    def check_game_status(self):
        if self.check_win():
            self.show_message("恭喜你赢了！")
        elif self.check_game_over():
            self.show_message("游戏结束！")
    
    def show_message(self, message):
        message_font = font.Font(family="Helvetica Neue", size=24, weight="bold")
        message_window = tk.Toplevel(self.root)
        message_window.title("游戏结果")
        message_window.geometry("300x150")
        message_window.resizable(False, False)
        message_window.configure(bg="#faf8ef")
        
        label = tk.Label(message_window, text=message, font=message_font, bg="#faf8ef", fg="#776e65")
        label.pack(expand=True)
        
        button = tk.Button(message_window, text="重新开始", font=font.Font(family="Helvetica Neue", size=14), 
                          bg="#8f7a66", fg="#f9f6f2", command=lambda: self.restart_game(message_window))
        button.pack(pady=20)
    
    def restart_game(self, message_window):
        message_window.destroy()
        self.board = [[0 for _ in range(4)] for _ in range(4)]
        self.score = 0
        self.initialize_board()
        self.update_board()

if __name__ == "__main__":
    root = tk.Tk()
    game = Game2048(root)
    root.mainloop()