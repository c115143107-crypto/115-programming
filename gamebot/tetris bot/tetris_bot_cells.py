# %% [markdown]
# # 俄羅斯方塊 Bot（VS Code Interactive Code Cell 版）
# 
# ### 使用方式（在 VS Code 中執行）
# 1. 確保已安裝 VS Code 官方 **Python** 與 **Jupyter** 擴充套件。
# 2. 開啟本檔案後，每個 `# %%` 區塊上方會出現 **`Run Cell`（執行儲存格）** 按鈕（或按 `Shift + Enter` 執行目前區塊並跳至下一格）。
# 3. 建議將 **VS Code 視窗** 與 **遊戲視窗** 左右並排（不要全螢幕遮擋），依序執行以下區塊：
#    - **區塊 1**：載入參數與座標設定（預設會在啟動時自動移動滑鼠至 `(476, 421)` 點擊 Resume）。
#    - **區塊 2**：載入核心辨識與試算函式。
#    - **區塊 3 / 4 / 5**：依需求點擊對應的 `Run Cell`（離線試算 / 檢查座標 / 啟動自動遊玩）。

# %%
# 1. 匯入套件與參數設定
import time
import pyautogui

# --- 座標設定（請依實際螢幕修改） ---
BOARD_TOP_LEFT = (325, 216)      # 盤面內側左上角
BOARD_TOP_RIGHT = (623, 205)     # 盤面內側右上角
NEXT_TOP_LEFT = (665, 275)       # NEXT 第一塊左上角
NEXT_BOTTOM_RIGHT = (707, 307)   # NEXT 第一塊右下角

# --- 自動點擊 Resume 按鈕設定 ---
RESUME_BUTTON_POS = (476, 421)   # Resume 按鈕螢幕座標
MOUSE_MOVE_DURATION = 0.2        # 滑鼠移動到 Resume 按鈕的時間（秒）
FOCUS_WAIT = 0.3                 # 點擊 Resume 後等待畫面恢復的時間（秒）
RESUME_KEY = None                # 若除了點擊按鈕外還需按鍵解除暫停可填（如 'p'），否則為 None

# --- 遊戲與辨識參數 ---
ROWS, COLS = 20, 10
START_DELAY = 3                  # 執行後等待幾秒再移動滑鼠點擊 Resume
SETTLE_DELAY = 0.5               # 等落地和消行動畫；請依畫面調整
RETRY_DELAY = 0.2                # 盤面不一致時，隔多久再拍一次
RETRY_COUNT = 2                  # 最多重新拍幾次（不含第一次）
KEY_DELAY = 0.05
EMPTY_MAX_SUM = 140              # 黑色是 (0, 0, 0)；容許截圖有少量雜訊
COLOR_DISTANCE = 40
MIN_COLOR_PIXELS = 10
TOP_ROWS_TO_IGNORE = 4           # 畫面上正在下落的新方塊，不算已落地方塊

# 每種方塊的初始方向
SHAPES = {
    "I": [[1, 1, 1, 1]],
    "J": [[1, 0, 0], [1, 1, 1]],
    "L": [[0, 0, 1], [1, 1, 1]],
    "O": [[1, 1], [1, 1]],
    "S": [[0, 1, 1], [1, 1, 0]],
    "T": [[0, 1, 0], [1, 1, 1]],
    "Z": [[1, 1, 0], [0, 1, 1]],
}

# NEXT 區塊的顏色特徵
COLORS = {
    "I": (0, 221, 242), "J": (0, 106, 254),
    "L": (254, 127, 0), "O": (255, 233, 2),
    "S": (8, 216, 10), "T": (171, 46, 204), "Z": (228, 33, 11),
}

# 初始方向、順時針轉 1、2、3 次之後的左邊界欄號
START_COLS = {
    "I": [3, 5], "J": [3, 4, 3, 3], "L": [3, 4, 3, 3],
    "O": [4], "S": [3, 4], "T": [3, 4, 3, 3], "Z": [3, 4],
}

print(f"設定載入完成！啟動時將自動移動滑鼠至 {RESUME_BUTTON_POS} 點擊 Resume。")

# %%
# 2. 核心函式定義（畫面辨識、模擬試算、自動點擊 Resume 與按鍵控制）

def check_settings():
    """座標未填好時停止，避免對錯誤的位置取樣。"""
    points = (BOARD_TOP_LEFT, BOARD_TOP_RIGHT, NEXT_TOP_LEFT, NEXT_BOTTOM_RIGHT)
    if any(p is None for p in points):
        raise ValueError("請先在第一個儲存格填好盤面與 NEXT 的四個座標。")
    if BOARD_TOP_RIGHT[0] <= BOARD_TOP_LEFT[0]:
        raise ValueError("盤面右上角必須在左上角的右邊。")
    if abs(BOARD_TOP_RIGHT[1] - BOARD_TOP_LEFT[1]) > 15:
        print(f"警告：盤面左右上角 Y 座標相差 {abs(BOARD_TOP_RIGHT[1] - BOARD_TOP_LEFT[1])} 像素，建議確認是否水平。")
    if (NEXT_BOTTOM_RIGHT[0] <= NEXT_TOP_LEFT[0]
            or NEXT_BOTTOM_RIGHT[1] <= NEXT_TOP_LEFT[1]):
        raise ValueError("NEXT 矩形的座標不正確。")


def focus_and_resume_game():
    """將滑鼠移至 RESUME_BUTTON_POS (476, 421) 並點擊 Resume，取得視窗焦點後開始遊戲。"""
    if RESUME_BUTTON_POS is not None:
        x, y = RESUME_BUTTON_POS
        print(f"移動滑鼠至 ({x}, {y}) 並按下 Resume...")
        pyautogui.moveTo(x, y, duration=MOUSE_MOVE_DURATION)
        pyautogui.click()
        time.sleep(FOCUS_WAIT)

    if RESUME_KEY is not None:
        print(f"按下 '{RESUME_KEY}' 解除遊戲暫停...")
        pyautogui.press(RESUME_KEY)
        time.sleep(FOCUS_WAIT)


def cell_center(row, col):
    """第 row 列、第 col 欄的中心點，列和欄都從 0 開始。"""
    size = (BOARD_TOP_RIGHT[0] - BOARD_TOP_LEFT[0]) / COLS
    x = BOARD_TOP_LEFT[0] + (col + 0.5) * size
    y = BOARD_TOP_LEFT[1] + (row + 0.5) * size
    return round(x), round(y)


def read_board(image):
    """看每格中心是否接近黑色；回傳 20 列、10 欄的 0/1 清單。"""
    board = []
    for row in range(ROWS):
        line = []
        for col in range(COLS):
            rgb = image.getpixel(cell_center(row, col))[:3]
            line.append(0 if sum(rgb) <= EMPTY_MAX_SUM else 1)
        board.append(line)
    return board


def read_next(image):
    """掃描 NEXT 第一塊的矩形，票數最多的顏色代表方塊種類。"""
    votes = {name: 0 for name in COLORS}
    for y in range(NEXT_TOP_LEFT[1], NEXT_BOTTOM_RIGHT[1], 2):
        for x in range(NEXT_TOP_LEFT[0], NEXT_BOTTOM_RIGHT[0], 2):
            rgb = image.getpixel((x, y))[:3]
            for name, color in COLORS.items():
                distance = sum((rgb[i] - color[i]) ** 2 for i in range(3))
                if distance <= COLOR_DISTANCE ** 2:
                    votes[name] += 1
                    break
    winner = max(votes, key=votes.get)
    return (winner if votes[winner] >= MIN_COLOR_PIXELS else None), votes


def rotate(shape):
    return [list(row) for row in zip(*shape[::-1])]


def rotations(shape):
    result = []
    while shape not in result:
        result.append(shape)
        shape = rotate(shape)
    return result


def fits(board, shape, row, col):
    for r in range(len(shape)):
        for c in range(len(shape[0])):
            if shape[r][c]:
                y, x = row + r, col + c
                if y < 0 or y >= ROWS or x < 0 or x >= COLS or board[y][x]:
                    return False
    return True


def drop_row(board, shape, col):
    if not fits(board, shape, 0, col):
        return None
    row = 0
    while fits(board, shape, row + 1, col):
        row += 1
    return row


def place_and_clear(board, shape, row, col):
    new_board = [line[:] for line in board]
    for r in range(len(shape)):
        for c in range(len(shape[0])):
            if shape[r][c]:
                new_board[row + r][col + c] = 1
    remaining = [line for line in new_board if 0 in line]
    cleared = ROWS - len(remaining)
    return [[0] * COLS for _ in range(cleared)] + remaining, cleared


def count_holes(board):
    holes = 0
    for col in range(COLS):
        covered = False
        for row in range(ROWS):
            if board[row][col]:
                covered = True
            elif covered:
                holes += 1
    return holes


def choose_move(board, piece):
    best = None
    for turns, shape in enumerate(rotations(SHAPES[piece])):
        for col in range(COLS - len(shape[0]) + 1):
            row = drop_row(board, shape, col)
            if row is None:
                continue
            after, cleared = place_and_clear(board, shape, row, col)
            score = row + 100 * cleared - 50 * count_holes(after)
            if best is None or score > best[0]:
                best = (score, turns, col, row, after)
    return best


def send_move(piece, turns, col):
    for _ in range(turns):
        pyautogui.press("up")
        time.sleep(KEY_DELAY)
    distance = col - START_COLS[piece][turns]
    for _ in range(abs(distance)):
        pyautogui.press("right" if distance > 0 else "left")
        time.sleep(KEY_DELAY)
    pyautogui.press("space")


def show_board(board):
    print("   0123456789")
    for row, line in enumerate(board):
        print(f"{row:2} " + "".join("#" if cell else "." for cell in line))


def check_board(expected):
    for attempt in range(RETRY_COUNT + 1):
        actual = read_board(pyautogui.screenshot())
        if actual[TOP_ROWS_TO_IGNORE:] == expected[TOP_ROWS_TO_IGNORE:]:
            if attempt > 0:
                print(f"重新檢查第 {attempt} 次後，盤面一致，繼續。")
            return True, actual
        if attempt < RETRY_COUNT:
            print(f"盤面暫時不一致，等待 {RETRY_DELAY} 秒後重新檢查。")
            time.sleep(RETRY_DELAY)
    return False, actual


def countdown(auto_resume=True):
    print(f"{START_DELAY} 秒後自動點擊 Resume {RESUME_BUTTON_POS} 並開始執行...")
    time.sleep(START_DELAY)
    if auto_resume:
        focus_and_resume_game()


print("核心函式定義完成！")

# %% [markdown]
# ---
# ### 3. 執行模式選擇
# 請點擊下方對應區塊上方的 **`Run Cell`** 按鈕：

# %%
# [模式 A] 離線試算展示（不讀取螢幕、不按鍵，測試演算法）
def demo():
    board = [[0] * COLS for _ in range(ROWS)]
    board[-1] = [1, 1, 1, 0, 0, 0, 1, 1, 1, 1]
    print("試算前：")
    show_board(board)
    score, turns, col, row, after = choose_move(board, "T")
    print(f"T：轉 {turns} 次，放第 {col} 欄、第 {row} 列，評分 {score}")
    print("試算後：")
    show_board(after)

demo()

# %%
# [模式 B] 檢查座標與 NEXT 辨識（會先自動點擊 (476, 421) Resume 再截圖）
def inspect_screen():
    check_settings()
    countdown(auto_resume=True)
    image = pyautogui.screenshot()
    show_board(read_board(image))
    piece, votes = read_next(image)
    print(f"NEXT 辨識結果：{piece}；各顏色票數：{votes}")

inspect_screen()

# %%
# [模式 C] 啟動自動遊玩（會先移動滑鼠到 (476, 421) 點擊 Resume 後再開始執行）
# 提示：若要緊急停止，請將滑鼠快速甩到螢幕四個角落（觸發 PyAutoGUI FailSafe），或點擊 Interactive 視窗上方的「中斷 (Interrupt)」按鈕。
def play():
    check_settings()
    countdown(auto_resume=True)
    image = pyautogui.screenshot()
    board = read_board(image)
    if any(any(line) for line in board[TOP_ROWS_TO_IGNORE:]):
        print("盤面下方不是空的；請從新的遊戲開始，並檢查座標。")
        return
    current, _ = read_next(image)
    if current is None:
        print("無法辨識 NEXT，請先執行 [模式 B] 檢查。")
        return
    print(f"記住下一塊 {current}，讓第一塊直接落下。")
    pyautogui.press("space")
    time.sleep(SETTLE_DELAY)
    board = read_board(pyautogui.screenshot())
    if sum(sum(line) for line in board[TOP_ROWS_TO_IGNORE:]) != 4:
        print("第一塊落地後未讀到四格，停止；請檢查焦點、座標、是否仍處於暫停狀態，以及等待時間。")
        return
    board[:TOP_ROWS_TO_IGNORE] = [[0] * COLS for _ in range(TOP_ROWS_TO_IGNORE)]

    try:
        while True:
            next_piece, _ = read_next(pyautogui.screenshot())
            if next_piece is None:
                print("無法辨識下一塊，停止。")
                return
            move = choose_move(board, current)
            if move is None:
                print("沒有可放的位置，停止。")
                return
            score, turns, col, row, expected = move
            print(f"{current}：轉 {turns} 次，放第 {col} 欄、第 {row} 列，評分 {score}", flush=True)
            send_move(current, turns, col)
            time.sleep(SETTLE_DELAY)
            if any(any(line) for line in expected[:TOP_ROWS_TO_IGNORE]):
                print("堆疊已接近頂端，無法安全排除下落中的方塊，停止。")
                return
            matches, actual = check_board(expected)
            if not matches:
                print("重新檢查後，實際盤面仍與試算不同，停止。請檢查座標、按鍵和等待時間。")
                print("試算盤面：")
                show_board(expected)
                print("畫面盤面（上方可能包含正在下落的方塊）：")
                show_board(actual)
                return
            board = expected
            current = next_piece
    except (pyautogui.FailSafeException, KeyboardInterrupt):
        print("\n已安全停止 Bot。")

play()
