import cv2
import numpy as np
import mediapipe as mp
import random
import time

# ================== TETRIS CONFIG ==================
BLOCK = 30
COLS, ROWS = 10, 20
W, H = COLS * BLOCK, ROWS * BLOCK

SHAPES = [
    [[1,1,1,1]],
    [[1,1],[1,1]],
    [[0,1,0],[1,1,1]],
    [[1,0,0],[1,1,1]],
    [[0,0,1],[1,1,1]],
]
COLORS = [(0,255,255),(255,255,0),(255,0,255),(255,165,0),(0,0,255)]

board = np.zeros((ROWS, COLS), dtype=int)

def new_piece():
    i = random.randint(0, len(SHAPES)-1)
    return {"shape": SHAPES[i], "color": COLORS[i], "x": COLS//2-1, "y": 0}

piece = new_piece()
last_drop = time.time()

# ================== MEDIAPIPE ==================
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1)
mp_draw = mp.solutions.drawing_utils

# ================== UTILS ==================
def rotate(shape):
    return list(zip(*shape[::-1]))

def collision(px, py, shape):
    for y, row in enumerate(shape):
        for x, c in enumerate(row):
            if c:
                nx, ny = px+x, py+y
                if nx<0 or nx>=COLS or ny>=ROWS:
                    return True
                if ny>=0 and board[ny][nx]:
                    return True
    return False

def merge():
    for y,row in enumerate(piece["shape"]):
        for x,c in enumerate(row):
            if c:
                board[piece["y"]+y][piece["x"]+x]=1

def clear_lines():
    global board
    board = np.array([r for r in board if not all(r)])
    while len(board)<ROWS:
        board = np.vstack((np.zeros((1,COLS)), board))

def draw_block(img, x, y, color):
    cv2.rectangle(img,(x,y),(x+BLOCK,y+BLOCK),color,-1)
    cv2.rectangle(img,(x,y),(x+BLOCK,y+BLOCK),(0,0,0),1)

# ================== CAMERA ==================
cap = cv2.VideoCapture(0)

gesture_cooldown = 0

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.resize(frame, (W, H))
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    res = hands.process(rgb)

    h, w, _ = frame.shape
    gesture = None

    if res.multi_hand_landmarks:
        hand = res.multi_hand_landmarks[0]
        mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)

        lm = hand.landmark
        cx = int(lm[0].x * w)
        cy = int(lm[0].y * h)

        index_tip = lm[8].y
        middle_tip = lm[12].y

        fingers = [
            lm[8].y < lm[6].y,
            lm[12].y < lm[10].y,
            lm[16].y < lm[14].y,
            lm[20].y < lm[18].y,
        ]

        if all(f == False for f in fingers):
            gesture = "DROP"
        elif index_tip < middle_tip:
            gesture = "ROTATE"
        elif cx < w * 0.4:
            gesture = "LEFT"
        elif cx > w * 0.6:
            gesture = "RIGHT"
        elif cy > h * 0.6:
            gesture = "DOWN"

    # ===== Gesture Control =====
    if time.time() > gesture_cooldown:
        if gesture == "LEFT" and not collision(piece["x"]-1,piece["y"],piece["shape"]):
            piece["x"] -= 1
        elif gesture == "RIGHT" and not collision(piece["x"]+1,piece["y"],piece["shape"]):
            piece["x"] += 1
        elif gesture == "DOWN" and not collision(piece["x"],piece["y"]+1,piece["shape"]):
            piece["y"] += 1
        elif gesture == "ROTATE":
            r = rotate(piece["shape"])
            if not collision(piece["x"],piece["y"],r):
                piece["shape"] = r
        elif gesture == "DROP":
            while not collision(piece["x"],piece["y"]+1,piece["shape"]):
                piece["y"] += 1

        gesture_cooldown = time.time() + 0.3

    # ===== Auto Drop =====
    if time.time() - last_drop > 0.6:
        if not collision(piece["x"], piece["y"]+1, piece["shape"]):
            piece["y"] += 1
        else:
            merge()
            clear_lines()
            piece = new_piece()
        last_drop = time.time()

    overlay = frame.copy()

    for y in range(ROWS):
        for x in range(COLS):
            if board[y][x]:
                draw_block(overlay,x*BLOCK,y*BLOCK,(200,200,200))

    for y,row in enumerate(piece["shape"]):
        for x,c in enumerate(row):
            if c:
                draw_block(
                    overlay,
                    (piece["x"]+x)*BLOCK,
                    (piece["y"]+y)*BLOCK,
                    piece["color"]
                )

    frame = cv2.addWeighted(overlay,0.75,frame,0.25,0)
    cv2.putText(frame,f"Gesture: {gesture}",(10,30),
                cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)

    cv2.imshow("Gesture Tetris", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
