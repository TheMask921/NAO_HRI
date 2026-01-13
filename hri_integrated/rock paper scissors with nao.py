import cv2
import mediapipe as mp
import time
import random as rand
import socket
from threading import Thread, Lock

host = '0.0.0.0'
port = 8888

class SimpleServer:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        
        self.server_socket = None
        self.client_socket = None
        self.lock = Lock()

        self.start_server()

    def start_server(self):
        # Create a socket object
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(1)

        # Start a thread to accept connections
        thread = Thread(target=self.accept_connections, daemon=True)
        thread.start()

    def accept_connections(self):
        while True:
            client_socket, client_address = self.server_socket.accept()
            print(f"Connection from {client_address} established.")

            # Replace existing client
            with self.lock:
                self.client_socket = client_socket

    def send_signal(self, message):
        with self.lock:
            if self.client_socket is None:
                print("No client connected.")
                return

            try:
                self.client_socket.sendall(message.encode())
            except Exception:
                print("Client disconnected.")
                self.client_socket = None
                
def detect_move(results, frame, drawingModule, hands_module, hold_for_play, draw_timer,server):
    player_move = "UNKNOWN"
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:

            if hold_for_play or time.time() - draw_timer <= 2:
                drawingModule.draw_landmarks(frame, hand_landmarks, hands_module.HAND_CONNECTIONS)
# 1 = finger up and 0 = finger down and thumb isnt noted as it isnt needed for gestures and was causing noise
            current_state = ""
            current_state += "1" if get_finger_status(hands_module, hand_landmarks, 'INDEX') else "0"
            current_state += "1" if get_finger_status(hands_module, hand_landmarks, 'MIDDLE') else "0"
            current_state += "1" if get_finger_status(hands_module, hand_landmarks, 'RING') else "0"
            current_state += "1" if get_finger_status(hands_module, hand_landmarks, 'PINKY') else "0"

            if current_state == "0000":
                player_move = 0    # Rock
                #server.send_signal("Rock") 
                #print("Rock")
            elif current_state == "1111":
                player_move = 1    # Paper
                #server.send_signal("Paper")
                #print("Paper")
            elif current_state == "1100":
                player_move = 2    # Scissors
                #server.send_signal("Scissors")
                #print("Scissors")
    return player_move

def calculate_game(player_move):
    outcome = "draw"
    possible_moves = ["Rock", "Paper", "Scissors"]
    possible_wins = {"Rock": "Scissors", "Paper": "Rock", "Scissors": "Paper"}
    NAO_move = possible_moves[rand.randint(0, 2)]
    player_move = possible_moves[player_move]
    print("NAO Chose :"+NAO_move)
    print("You Chose :"+player_move)
    
    if NAO_move == player_move:
        outcome = "draw"
    if possible_wins[player_move] == NAO_move  :
        outcome = "wins"
    if possible_wins[NAO_move] == player_move :
        outcome = "lost"
    return outcome,player_move,NAO_move



def get_finger_status(hands_module, hand_landmarks, finger_name):
    finger_id_map = {'INDEX': 8, 'MIDDLE': 12, 'RING': 16, 'PINKY': 20}

    finger_tip_y = hand_landmarks.landmark[finger_id_map[finger_name]].y
    finger_dip_y = hand_landmarks.landmark[finger_id_map[finger_name] - 1].y
    finger_mcp_y = hand_landmarks.landmark[finger_id_map[finger_name] - 2].y

    return finger_tip_y < finger_mcp_y



def start_video(server_host, server_port):
    print("Starting server...")
    server = SimpleServer(server_host, server_port)
    drawingModule = mp.solutions.drawing_utils
    hands_module = mp.solutions.hands

    capture = cv2.VideoCapture(0)

    start_time = 0.0
    timer_started = False
    time_left_now = 3
    hold_for_play = False
    draw_timer = 0.0
    game_over_text = ""
    computer_played = ""
    with hands_module.Hands(static_image_mode=False, min_detection_confidence=0.7,
                            min_tracking_confidence=0.4, max_num_hands=2) as hands:
        while True:

            if timer_started:
                now_time = time.time()
                time_elapsed = now_time - start_time
                if time_elapsed >= 1:
                    time_left_now -= 1
                    start_time = now_time
                    if time_left_now <= 0:
                        hold_for_play = True
                        timer_started = False

            ret, frame = capture.read()
            results = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            player_move_str = detect_move(results,frame,drawingModule,hands_module,hold_for_play,draw_timer, server)
### calculate_game after here
            player_move = player_move_str  # numeric 0/1/2 from detect_move

            if hold_for_play and player_move != "UNKNOWN":
                hold_for_play = False
                draw_timer = time.time()
                move_name = ["Rock", "Paper", "Scissors"][player_move]
                print("Player played " + move_name)
                who_won, player_move_name, nao_move_name = calculate_game(player_move)
                computer_played = "You: " + player_move_name + " | Computer: " + nao_move_name
                server.send_signal(nao_move_name)
                if (who_won=="wins"):
                    game_over_text = "You've " + who_won + " congratulations!"
                    server.send_signal("wins "+nao_move_name)
                    
                elif (who_won=="lost"):
                    game_over_text = "You " + who_won + ", better luck next time"
                    server.send_signal("lose "+nao_move_name)
                elif who_won == "draw":
                    game_over_text = "It's a draw!"
                    server.send_signal("draw "+nao_move_name)
                else:
                    game_over_text = "ERROR"
                    
            font = cv2.FONT_HERSHEY_COMPLEX

            if not hold_for_play and not timer_started:
                    text_to_display = game_over_text + " " + computer_played
                    position = (10, 450)
                    font_scale = 0.75
                    line_type = cv2.LINE_AA # Using anti-aliased line for smoother text
                    # 1. Draw the black outline (thickness doubled from original)
                    cv2.putText(frame,
                                text_to_display,
                                position,
                                font,
                                font_scale,
                                (0, 0, 0),  # Black color (BGR)
                                6,          # Outline thickness (e.g., 4 or 3 depending on preference)
                                line_type)

                    # 2. Draw the main white text on top
                    cv2.putText(frame,
                                text_to_display,
                                position,
                                font,
                                font_scale,
                                (255, 255, 255), # White color (BGR)
                                2,               # Main text thickness
                                line_type)

            label_text = "PRESS SPACE TO START!"
            if hold_for_play:
                label_text = "PLAY NOW!"
            elif timer_started:
                label_text = "PLAY STARTS IN " + str(time_left_now)

            cv2.putText(frame,
                        label_text,
                        (150, 50),
                        font, 1,
                        (0, 0, 0),
                        6,
                        cv2.LINE_4)
            cv2.putText(frame,
                        label_text,
                        (150, 50),
                        font, 1,
                        (0, 255, 255),
                        2,
                        cv2.LINE_4)

            cv2.imshow('Rock Paper Scissors!', frame)

            if cv2.waitKey(1) == 32:
                print("pressed space")
                start_time = time.time()
                timer_started = True
                time_left_now = 3

            if cv2.waitKey(1) == 27:
                break

    cv2.destroyAllWindows()
    capture.release()


if __name__ == "__main__":
    start_video(host, port)
