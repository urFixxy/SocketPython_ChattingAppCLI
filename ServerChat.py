import threading
from socket import *
import sys
from datetime import datetime


class ChatServer:
    def __init__(self):
        if len(sys.argv) != 3:
            print(f"Usage: python {sys.argv[0]} <HOST> <PORT>")
            sys.exit(1)

        self.HOST = sys.argv[1]
        self.PORT = int(sys.argv[2])
        self.clients = {}
        self.next_id = 1
        self.lock = threading.Lock()
        self.is_running = True
        
        self.CYAN = "\033[96m"
        self.GREEN = "\033[92m"
        self.YELLOW = "\033[93m"
        self.RED = "\033[91m"
        self.MAGENTA = "\033[95m"
        self.RESET = "\033[0m"

    # TIMESTAMP
    def get_timestamp(self):
        return datetime.now().strftime("%H:%M:%S")
    
    # SAFE PRINT
    def clear_current_line(self):
        """Hapus baris terminal saat ini"""
        sys.stdout.write("\r" + " " * 150 + "\r")
        sys.stdout.flush()

    def print_server_prompt(self):
        """Selalu tampilkan kembali prompt SERVER"""
        timestamp = self.get_timestamp()
        sys.stdout.write(f"[{self.CYAN}{timestamp}{self.RESET}] {self.YELLOW}INPUT{self.RESET} >> ")
        sys.stdout.flush()

    def safe_print(self, message):
        """Print pesan di atas prompt SERVER tanpa merusak input"""
        with self.lock:
            self.clear_current_line()
            print(message)
            self.print_server_prompt()
            
    # HELP CLIENT
    def show_help_client(self):
        return """
╔══════════════════════════════════════════════════╗
║           SERVER COMMAND YANG TERSEDIA           ║
╠══════════════════════════════════════════════════╣
║ @<username> <pesan>      - Pesan privat by usr   ║
║ @<id> <pesan>            - Pesan privat by id    ║
║ /help                    - Melihat bantuan       ║
║ /list                    - Lihat user online     ║
║ /exit                    - Keluar                ║
║ <pesan biasa>            - Kirim pesan ke semua  ║
╚══════════════════════════════════════════════════╝
"""

    # HELP SERVER
    def show_help_server(self):
        return """
╔══════════════════════════════════════════════════╗
║           SERVER COMMAND YANG TERSEDIA           ║
╠══════════════════════════════════════════════════╣
║ /send <username> <pesan> - Pesan privat by usr   ║
║ /sendid <id> <pesan>     - Pesan privat by id    ║
║ /help                    - Melihat bantuan       ║
║ /list                    - Lihat user online     ║
║ /shut                    - Matikan server        ║
║ <pesan biasa>            - Broadcast ke semua    ║
╚══════════════════════════════════════════════════╝
"""

    # SOCKET SETUP
    def create_socket(self):
        try:
            self.sockTCP = socket(AF_INET, SOCK_STREAM)
            self.sockTCP.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
            self.sockTCP.bind((self.HOST, self.PORT))
            self.sockTCP.listen(10)

            print("=" * 39)
            print(f"{self.CYAN}Server berjalan di {self.HOST}:{self.PORT}{self.RESET}")
            print("=" * 39)
        except OSError as e:
            print(f"Error: Gagal bind ke {self.HOST}:{self.PORT}")
            sys.exit(1)

    # BROADCAST
    def broadcast(self, message, exclude_id=None):
        with self.lock:
            dead_clients = []
            timestamp = self.get_timestamp()

            for cid, (conn, addr, username) in self.clients.items():
                if cid == exclude_id:
                    continue
                try:
                    conn.send(f"[{self.CYAN}{timestamp}{self.RESET}] {message}".encode())
                except:
                    dead_clients.append(cid)

            for cid in dead_clients:
                del self.clients[cid]

    # PRIVATE BY USERNAME
    def private_by_username(self, sender, target_name, message):
        with self.lock:
            timestamp = self.get_timestamp()
            for cid, (conn, _, username) in self.clients.items():
                if username.lower() == target_name.lower():
                    try:
                        conn.send(f"[{self.CYAN}{timestamp}{self.RESET}] [{self.MAGENTA}PRIVATE dari {sender}{self.RESET}]: {message}".encode())
                        return True
                    except Exception as e:
                        print(f"Error kirim ke [{cid}] {username}: {e}")
                        return False
                    
            print(f"{self.RED}Username {target_name} tidak ditemukan. Klien terdaftar: {[uname for _, _, uname in self.clients.values()]}{self.RESET}")
        return False

    # PRIVATE BY ID
    def private_by_id(self, sender, target_id, message):
        with self.lock:
            timestamp = self.get_timestamp()
            if target_id in self.clients:
                conn, _, username = self.clients[target_id]
                try:
                    conn.send(f"[{self.CYAN}{timestamp}{self.RESET}] [{self.MAGENTA}PRIVATE dari {sender}{self.RESET}]: {message}".encode())
                    return True
                except Exception as e:
                    print(f"Error kirim ke ID {target_id}: {e}")
                    return False
            else:
                print(f"{self.RED}ID {target_id} tidak ditemukan. Klien terdaftar: {list(self.clients.keys())}{self.RESET}")
        return False

    # SERVER HANDLER
    def server_handler(self):
        while True:
            try:
                self.print_server_prompt()
                msg = input()

                # EXIT
                if msg.lower() == "/shut":
                    self.is_running = False

                    with self.lock:
                        for cid, (conn, _, _) in list(self.clients.items()):
                            try:
                                conn.shutdown(SHUT_RDWR)
                                conn.close()
                            except:
                                pass

                        self.clients.clear()

                    try:
                        self.sockTCP.close()
                    except:
                        pass

                    print(f"{self.MAGENTA}Server ditutup.{self.RESET}")
                    break

                # HELP
                elif msg.lower() == "/help":
                    print(self.show_help_server())

                # CLIENTS
                elif msg.lower() == "/list":
                    with self.lock:
                        print("\n╔══════════════════════════════════════════════════╗")
                        for cid, (_, addr, username) in self.clients.items():
                            print(f"\t[{cid}] {username} -> {addr}")
                        if not self.clients:
                            print("\t-- Tidak ada klien terhubung --")
                        print("╚══════════════════════════════════════════════════╝\n")

                # Kirim private ke id
                elif msg.startswith("/sendtoid"):
                    parts = msg.split(maxsplit=2)

                    if len(parts) < 3:
                        print("Format: /sendtoid <id> <pesan>")
                        continue

                    target = int(parts[1])
                    message = parts[2]

                    self.private_by_id("SERVER", target, message)

                # Kirim private ke username
                elif msg.startswith("/sendto"):
                    parts = msg.split(maxsplit=2)

                    if len(parts) < 3:
                        print("Format: /sendto <username> <pesan>")
                        continue

                    target = parts[1]
                    message = parts[2]

                    self.private_by_username("SERVER", target, message)

                # Broadcast
                elif msg:
                    self.broadcast(f"[{self.YELLOW}SERVER{self.RESET}]: {msg}")

            except:
                break

    # CLIENT HANDLER
    def client_handler(self, client_id, conn, addr):
        username = None
        try:
            conn.send("Masukkan username: ".encode())
            username = conn.recv(1024).decode().strip()

            if not username:
                username = f"User{client_id}"

            with self.lock:
                self.clients[client_id] = (conn, addr, username)

            timestamp = self.get_timestamp()
            self.safe_print(f"[{self.CYAN}{timestamp}{self.RESET}] [{client_id}] {username} bergabung")
            self.broadcast(f"{username} telah bergabung ke chat", client_id)

            while True:
                data = conn.recv(1024)
                if not data:
                    break

                pesan = data.decode().strip()
                if not pesan:
                    continue
                
                # LIST
                if pesan.lower() == "/list":
                    with self.lock:
                        list_msg = "╔═════════════════════════════════════════╗\n"
                        for cid, (_, addr, uname) in self.clients.items():
                            list_msg += f"\t\t[{cid}] {uname}\n"
                        list_msg += "╚═════════════════════════════════════════╝\n"
                    conn.send(list_msg.encode())

                # HELP
                elif pesan.lower() == "/help":
                    help_text = self.show_help_client()
                    conn.send(help_text.encode())

                # PRIVATE CHAT
                elif pesan.startswith("@"):
                    try:
                        parts = pesan[1:].split(" ", 1)

                        if len(parts) < 2:
                            conn.send("Gunakan: @id pesan atau @username pesan".encode())
                            continue

                        target = parts[0]
                        message = parts[1]

                        if target.isdigit():
                            success = self.private_by_id(username, int(target), message)
                            conn.send(f"{self.GREEN}Pesan dikirim ke [{target}] {self.RESET}".encode())
                        else:
                            success = self.private_by_username(username, target, message)
                            conn.send(f"{self.GREEN}Pesan dikirim ke [{target}] {self.RESET}".encode())

                        if not success:
                            conn.send("User tidak ditemukan".encode())

                    except:
                        conn.send("Format salah".encode())

                # PUBLIC CHAT
                else:
                    timestamp = self.get_timestamp()
                    self.safe_print(f"[{self.CYAN}{timestamp}{self.RESET}] [{self.GREEN}{username}{self.RESET}]: {pesan}")
                    self.broadcast(f"[{username}]: {pesan}", client_id)

        except:
            pass

        finally:
            with self.lock:
                if client_id in self.clients:
                    username = self.clients[client_id][2]
                    del self.clients[client_id]

            if username:
                timestamp = self.get_timestamp()
                self.safe_print(f"[{self.CYAN}{timestamp}{self.RESET}] [{client_id}] {username} keluar")
                self.broadcast(f"{username} telah keluar dari chat")
            conn.close()

    # ACCEPT CLIENT
    def accept_client(self):
        try:
            while self.is_running:
                try:
                    conn, addr = self.sockTCP.accept()

                    with self.lock:
                        cid = self.next_id
                        self.next_id += 1
                        
                    threading.Thread(
                        target=self.client_handler,
                        args=(cid, conn, addr),
                        daemon=False
                    ).start()
                except OSError:
                    if not self.is_running:
                        break
                    raise
        except OSError as e:
            if self.is_running:
                print(f"Error accept_client: {e}")
                sys.exit(1)

    # RUN
    def run(self):
        self.create_socket()

        threading.Thread(
            target=self.server_handler,
            daemon=False
        ).start()

        self.accept_client()

if __name__ == "__main__":
    server = ChatServer()
    server.run()