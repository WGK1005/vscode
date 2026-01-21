import cv2
import mediapipe as mp
import numpy as np
import random
import time

# --- 配置区域 ---
# 摄像头画面大小 (建议不要太大，影响性能)
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

# 游戏区域配置
BLOCK_SIZE = 30 # 每个方块的像素大小
GRID_WIDTH = 10 # 游戏横向方块数
GRID_HEIGHT = 20 # 游戏纵向方块数

GAME_AREA_WIDTH = GRID_WIDTH * BLOCK_SIZE
GAME_AREA_HEIGHT = GRID_HEIGHT * BLOCK_SIZE

# 手势控制阈值
PINCH_THRESHOLD = 0.05 # 捏合动作的距离阈值
CONTROL_DEAD_ZONE = 0.15 # 中间不操作的死区范围 (0.0 - 1.0)

# 颜色定义 (B, G, R)
COLORS = [
    (0, 0, 0),       # 0: 背景黑
    (255, 100, 100), # 1: I - 蓝
    (100, 255, 100), # 2: O - 绿
    (100, 100, 255), # 3: T - 红
    (255, 255, 100), # 4: S - 青
    (255, 100, 255), # 5: Z - 紫
    (100, 255, 255), # 6: J - 黄
    (255, 165, 0)    # 7: L - 橙
]

# 方块形状定义
SHAPES = [
    [[1, 1, 1, 1]], # I
    [[2, 2], [2, 2]], # O
    [[0, 3, 0], [3, 3, 3]], # T
    [[0, 4, 4], [4, 4, 0]], # S
    [[5, 5, 0], [0, 5, 5]], # Z
    [[6, 0, 0], [6, 6, 6]], # J
    [[0, 0, 7], [7, 7, 7]]  # L
]

# --- 俄罗斯方块逻辑类 ---
class Piece:
    def __init__(self, x, y, shape):
        self.x = x
        self.y = y
        self.shape = shape
        self.color_idx = SHAPES.index(shape) + 1

    def rotate(self):
        # 矩阵逆时针旋转 90 度
        self.shape = [list(row) for row in zip(*self.shape[::-1])]

class TetrisGame:
    def __init__(self):
        self.grid = [[0] * GRID_WIDTH for _ in range(GRID_HEIGHT)]
        self.current_piece = self.new_piece()
        self.game_over = False
        self.score = 0
        self.last_fall_time = time.time()
        self.fall_speed = 1.0 # 初始下落间隔(秒)

    def new_piece(self):
        shape = random.choice(SHAPES)
        # 在顶部中间生成
        return Piece(GRID_WIDTH // 2 - len(shape[0]) // 2, 0, shape)

    def check_collision(self, dx=0, dy=0, shape=None):
        piece_shape = shape if shape else self.current_piece.shape
        for i, row in enumerate(piece_shape):
            for j, cell in enumerate(row):
                if cell:
                    nx = self.current_piece.x + j + dx
                    ny = self.current_piece.y + i + dy
                    # 检查边界和是否碰到已固定方块
                    if nx < 0 or nx >= GRID_WIDTH or ny >= GRID_HEIGHT or (ny >= 0 and self.grid[ny][nx]):
                        return True
        return False

    def lock_piece(self):
        for i, row in enumerate(self.current_piece.shape):
            for j, cell in enumerate(row):
                if cell:
                    self.grid[self.current_piece.y + i][self.current_piece.x + j] = self.current_piece.color_idx
        self.clear_lines()
        self.current_piece = self.new_piece()
        if self.check_collision():
            self.game_over = True

    def clear_lines(self):
        lines_cleared = 0
        new_grid = [row for row in self.grid if any(cell == 0 for cell in row)]
        lines_cleared = GRID_HEIGHT - len(new_grid)
        # 顶部补空行
        for _ in range(lines_cleared):
            new_grid.insert(0, [0] * GRID_WIDTH)
        self.grid = new_grid
        self.score += lines_cleared * 100
        # 稍微增加难度
        if lines_cleared > 0 and self.fall_speed > 0.2:
            self.fall_speed -= 0.05

    def update(self, action=None):
        if self.game_over: return

        # 处理手势动作
        if action == 'left':
            if not self.check_collision(dx=-1):
                self.current_piece.x -= 1
        elif action == 'right':
            if not self.check_collision(dx=1):
                self.current_piece.x += 1
        elif action == 'rotate':
            rotated_shape = [list(row) for row in zip(*self.current_piece.shape[::-1])]
            if not self.check_collision(shape=rotated_shape):
                self.current_piece.shape = rotated_shape
        
        # 自动下落机制 (如果是 'down' 动作则加速)
        current_speed = self.fall_speed if action != 'down' else 0.1
        if time.time() - self.last_fall_time > current_speed:
            if not self.check_collision(dy=1):
                self.current_piece.y += 1
            else:
                self.lock_piece()
            self.last_fall_time = time.time()

    def draw(self, frame, offset_x, offset_y):
        # 绘制背景网格
        cv2.rectangle(frame, (offset_x, offset_y), (offset_x + GAME_AREA_WIDTH, offset_y + GAME_AREA_HEIGHT), (50, 50, 50), 2)
        
        # 绘制已固定的方块
        for y, row in enumerate(self.grid):
            for x, cell in enumerate(row):
                if cell:
                    color = COLORS[cell]
                    cv2.rectangle(frame, 
                                  (offset_x + x * BLOCK_SIZE, offset_y + y * BLOCK_SIZE), 
                                  (offset_x + (x + 1) * BLOCK_SIZE - 1, offset_y + (y + 1) * BLOCK_SIZE - 1), 
                                  color, -1)
        
        # 绘制当前下落的方块
        if not self.game_over:
            for i, row in enumerate(self.current_piece.shape):
                for j, cell in enumerate(row):
                    if cell:
                        color = COLORS[self.current_piece.color_idx]
                        cx = self.current_piece.x + j
                        cy = self.current_piece.y + i
                        if cy >= 0: # 只绘制在屏幕内的
                            cv2.rectangle(frame, 
                                          (offset_x + cx * BLOCK_SIZE, offset_y + cy * BLOCK_SIZE), 
                                          (offset_x + (cx + 1) * BLOCK_SIZE - 1, offset_y + (cy + 1) * BLOCK_SIZE - 1), 
                                          color, -1)
        
        # 绘制分数和结束状态
        cv2.putText(frame, f"Score: {self.score}", (offset_x, offset_y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        if self.game_over:
             cv2.putText(frame, "GAME OVER", (offset_x + 20, offset_y + GAME_AREA_HEIGHT // 2), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)

# --- 辅助函数：计算两点距离 ---
def calculate_distance(p1, p2):
    return np.sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2)

# --- 主程序 ---
def main():
    mp_hands = mp.solutions.hands
    hands = mp_hands.Hands(
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.5)
    mp_draw = mp.solutions.drawing_utils

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)

    game = TetrisGame()
    
    # 控制相关状态变量
    gesture_action = None
    last_move_time = 0
    move_cooldown = 0.15 # 左右移动冷却时间
    
    is_pinched = False # 记录上一帧是否处于捏合状态，防止连续旋转

    print("Tetris Started! Use your index finger to move, pinch to rotate.")

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            break

        # 镜像翻转画面，操作更直观
        frame = cv2.flip(frame, 1)
        h, w, c = frame.shape
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_frame)

        gesture_action = None
        current_time = time.time()

        # --- 手势识别逻辑 ---
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                # 获取关键点：食指指尖(8) 和 大拇指指尖(4)
                index_tip = hand_landmarks.landmark[8]
                thumb_tip = hand_landmarks.landmark[4]
                
                # 1. 旋转检测 (捏合动作)
                distance = calculate_distance(index_tip, thumb_tip)
                if distance < PINCH_THRESHOLD:
                    if not is_pinched: # 如果上一帧没捏合，这一帧捏合了 -> 触发旋转
                        gesture_action = 'rotate'
                        is_pinched = True
                        cv2.putText(frame, "Rotate!", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                else:
                    is_pinched = False # 重置捏合状态

                # 2. 左右移动和加速下落检测 (基于食指位置)
                # 定义屏幕的中心区域为死区，两边为移动区
                center_x = 0.5
                dead_zone_left = center_x - CONTROL_DEAD_ZONE
                dead_zone_right = center_x + CONTROL_DEAD_ZONE
                
                # 绘制控制区域辅助线
                cv2.line(frame, (int(w * dead_zone_left), 0), (int(w * dead_zone_left), h), (0, 255, 255), 1)
                cv2.line(frame, (int(w * dead_zone_right), 0), (int(w * dead_zone_right), h), (0, 255, 255), 1)
                cv2.line(frame, (0, int(h * 0.75)), (w, int(h * 0.75)), (0, 165, 255), 1) # 下落加速线

                if not gesture_action: # 如果没有触发旋转，再检测移动
                    if index_tip.y > 0.75: # 手在屏幕下方区域
                         gesture_action = 'down'
                         cv2.putText(frame, "Drop!", (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
                    elif current_time - last_move_time > move_cooldown:
                        if index_tip.x < dead_zone_left:
                            gesture_action = 'left'
                            last_move_time = current_time
                            cv2.putText(frame, "<< Left", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
                        elif index_tip.x > dead_zone_right:
                            gesture_action = 'right'
                            last_move_time = current_time
                            cv2.putText(frame, "Right >>", (w - 150, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
        
        # --- 游戏更新与渲染 ---
        game.update(gesture_action)
        
        # 计算游戏界面在摄像画面中的位置 (放在右侧)
        game_offset_x = w - GAME_AREA_WIDTH - 20
        game_offset_y = 50
        
        # 绘制一个半透明背景板给游戏区，让它更清晰
        overlay = frame.copy()
        cv2.rectangle(overlay, (game_offset_x - 10, game_offset_y - 30), 
                      (game_offset_x + GAME_AREA_WIDTH + 10, game_offset_y + GAME_AREA_HEIGHT + 10), (0,0,0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

        # 绘制游戏内容
        game.draw(frame, game_offset_x, game_offset_y)

        cv2.imshow('Gesture Controlled Tetris', frame)

        key = cv2.waitKey(5) & 0xFF
        if key == 27: # ESC退出
            break
        elif key == ord('r'): # R键重置
            game = TetrisGame()

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()