
from socket import *
import threading
import sys
import datetime
from datetime import datetime

disconnected = False   # FLAG GLOBAL
RED = "\033[91m"
RESET = "\033[0m"
CYAN = "\033[96m"
GREEN = "\033[92m"

def receive_messages(sock):
    global disconnected

    while disconnected == False:
        try:
            msg = sock.recv(2048).decode()
            timestamp = datetime.now().strftime('%H:%M:%S')

            # Server menutup koneksi → recv() akan kosong
            if not msg:
                print("\nServer telah ditutup. Koneksi terputus.")
                disconnected = True
                sock.close()
                break

            # Cetak pesan masuk tanpa merusak input
            print("\r" + " " * 80, end="")
            print("\r" + msg)
            print(f"[{CYAN}{timestamp}{RESET}] [{username}] > ", end="", flush=True)

        except:
            disconnected = True
            break


# ==============================
# CEK ARGUMEN
# ==============================
if len(sys.argv) != 3:
    print(f"Usage: python {sys.argv[0]} <HOST> <PORT>")
    sys.exit(1)

HOST = sys.argv[1]
PORT = int(sys.argv[2])

# ==============================
# KONEKSI KE SERVER
# ==============================
sock = socket(AF_INET, SOCK_STREAM)

try:
    sock.connect((HOST, PORT))
except:
    print("Tidak dapat terhubung ke server.")
    sys.exit(1)

# Terima permintaan username
server_msg = sock.recv(1024).decode()
print(server_msg, end="")

username = input().strip()
sock.send(username.encode())

title = f"Terhubung ke server sebagai {username}"
commands_data = [
    "1. Public chat     : Ketik pesan biasa",
    "2. Private by ID   : @id <pesan>",
    "3. Private by Name : @username <pesan>",
    "4. Bantuan         : /help",
    "5. List online     : /list",
    "6. Keluar          : /exit atau Ctrl+C"
]

# Cari panjang maksimal untuk border
max_length = max(len(title), max(len(line) for line in commands_data))
border = "═" * (max_length + 2)

# Header
print(f"╔{border}╗")
print(f"║{title.center(max_length + 2)}║")
print(f"║{'═' * (max_length + 2)}║")

# Commands dalam kotak
for cmd in commands_data:
    print("║" + CYAN + f"{cmd.ljust(max_length)}" + RESET +  "  ║")

print(f"╚{border}╝")
print("═" * (max_length + 4))

# ==============================
# THREAD TERIMA PESAN
# ==============================
threading.Thread(target=receive_messages, args=(sock,), daemon=True).start()

# ==============================
# KIRIM PESAN
# ==============================
while True:
    try:
        if disconnected:
            break

        timestamp = datetime.now().strftime('%H:%M:%S')
        msg = input(f"[{CYAN}{timestamp}{RESET}] [{username}] > ")
   
        if disconnected:
            break

        if msg.lower() == "/exit":
            break

        if msg.lower() == "/list":
            sock.send(msg.encode())
            continue

        if msg.lower() == "/help":
            sock.send(msg.encode())
            continue

        sock.send(msg.encode())

    except KeyboardInterrupt:
        break
    except:
        break

sock.close()

