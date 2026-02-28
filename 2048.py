import random
import os

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def initialize_board():
    board = [[0 for _ in range(4)] for _ in range(4)]
    add_random_tile(board)
    add_random_tile(board)
    return board

def add_random_tile(board):
    empty_cells = [(i, j) for i in range(4) for j in range(4) if board[i][j] == 0]
    if empty_cells:
        i, j = random.choice(empty_cells)
        board[i][j] = 2 if random.random() < 0.9 else 4

def print_board(board):
    clear_screen()
    print("2048 Game")
    print("-" * 25)
    for row in board:
        print("|", end="")
        for cell in row:
            if cell == 0:
                print("     |", end="")
            else:
                print(f"{cell:5d}|", end="")
        print()
        print("-" * 25)

def move_left(board):
    moved = False
    for i in range(4):
        row = board[i]
        new_row = [num for num in row if num != 0]
        for j in range(len(new_row) - 1):
            if new_row[j] == new_row[j + 1]:
                new_row[j] *= 2
                new_row[j + 1] = 0
                moved = True
        new_row = [num for num in new_row if num != 0]
        new_row.extend([0] * (4 - len(new_row)))
        if new_row != row:
            board[i] = new_row
            moved = True
    return moved

def move_right(board):
    for i in range(4):
        board[i].reverse()
    moved = move_left(board)
    for i in range(4):
        board[i].reverse()
    return moved

def move_up(board):
    transposed = list(map(list, zip(*board)))
    moved = move_left(transposed)
    for i in range(4):
        for j in range(4):
            board[j][i] = transposed[i][j]
    return moved

def move_down(board):
    transposed = list(map(list, zip(*board)))
    moved = move_right(transposed)
    for i in range(4):
        for j in range(4):
            board[j][i] = transposed[i][j]
    return moved

def check_game_over(board):
    for i in range(4):
        for j in range(4):
            if board[i][j] == 0:
                return False
    for i in range(4):
        for j in range(3):
            if board[i][j] == board[i][j + 1]:
                return False
    for i in range(3):
        for j in range(4):
            if board[i][j] == board[i + 1][j]:
                return False
    return True

def check_win(board):
    for i in range(4):
        for j in range(4):
            if board[i][j] == 2048:
                return True
    return False

def main():
    board = initialize_board()
    while True:
        print_board(board)
        if check_win(board):
            print("恭喜你赢了！")
            break
        if check_game_over(board):
            print("游戏结束！")
            break
        move = input("请输入方向 (w:上, s:下, a:左, d:右, q:退出): ").lower()
        if move == 'q':
            break
        moved = False
        if move == 'w':
            moved = move_up(board)
        elif move == 's':
            moved = move_down(board)
        elif move == 'a':
            moved = move_left(board)
        elif move == 'd':
            moved = move_right(board)
        else:
            print("无效的输入，请重新输入！")
            input("按回车键继续...")
            continue
        if moved:
            add_random_tile(board)

if __name__ == "__main__":
    main()