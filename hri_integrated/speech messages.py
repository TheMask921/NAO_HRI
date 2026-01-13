import socket
from threading import Thread, Lock
import time
import speech_recognition as sr
import keyboard

NAO_IP = "0.0.0.0"  
NAO_PORT = 8888 

       
def recognize_speech_from_mic(msg_recognised):
    # Create a Recognizer instance
    recognizer = sr.Recognizer()
    
    # Set up the microphone
    mic = sr.Microphone()

    with mic as source:
        print("Adjusting for ambient noise. Please wait...")
        recognizer.adjust_for_ambient_noise(source)
        print("Listening...")
        audio = recognizer.listen(source, timeout=10, phrase_time_limit=15)

    try:
        # Recognize speech using Google Web Speech API
        print("Recognizing...")
        # Set timeout to 5 seconds and phrase_time_limit to 10 seconds
        # You can adjust here!
        text = ""
        text = recognizer.recognize_google(audio)
        print("You said: " + text)
        msg_recognised=True
    except sr.UnknownValueError:
        print("Sorry, I could not understand the audio.")
    except sr.RequestError as e:
        print(f"Could not request results from Google Speech Recognition service; {e}")
    return msg_recognised, text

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
def messagefromspace(server):
    msg_recognised=False
    loop =True
    while (loop ==True):
        print("Press space to start speech recognition")
        while (msg_recognised==False):
                keyboard.read_key()
                if keyboard.is_pressed('esc'):
                    print("CLOSING SPEECH MESSAGING")
                    loop = False
                    break
                elif keyboard.is_pressed('space'):
                    print("STARTING PROGRAM")
                    msg_recognised, msg = recognize_speech_from_mic(msg_recognised)
                    print("Press Enter to send message or space again to retry message")
                    keypress = False
                    while (keypress == False):
                        if keyboard.is_pressed('space'):
                            msg_recognised=False
                            keypress = True
                        elif keyboard.is_pressed('enter'):
                            print("SENDING MESSAGE TO SPACE")
                            msg_recognised=True
                            loop =False
                            keypress = True
                        else:
                            pass
                else:
                    pass
        server.send_signal(msg)
        time.sleep(0.1)
        client_socket = server.client_socket
        if client_socket is None:
            print("No client connected.")
        Space_message = client_socket.recv(1024).decode()
        print(f"NAO: {Space_message}")    


def receivemessage(server):
    client_socket = server.client_socket
    if client_socket is None:
        print("No client connected.")
        return

    Space_message = client_socket.recv(1024).decode()
    print(f"NAO: {Space_message}")

print("Starting server...")
server = SimpleServer(NAO_IP, NAO_PORT)

# wait until NAO connects
while server.client_socket is None:
    time.sleep(0.01)
on = True
choice = 0
while (on == True):
    print("""
welcome to menu
Enter 1 for speech messaging from NAO in space
Enter 2 for sending a message to Earth to Space
Enter 3 for Exiting""")
    choice = int(input(""))
    match choice:
        case 1:
            messagefromspace(server)
        case 2:
            msg = input("Send to NAO: ")
            server.send_signal(msg)
            
        case 3:
            on = False
        case 0:
            pass
#---SERVER STUFF: Close the client socket---#
if server.client_socket:
    server.client_socket.close()
