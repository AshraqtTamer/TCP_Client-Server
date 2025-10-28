import threading
import socket
import os
import sys

# File Server Constants
SERVER_HOST = '127.0.0.1'
CHAT_SERVER_PORT = 55555
FILE_SERVER_PORT = 12345
BUFFER_SIZE = 1024
FILES_DIR = 'FILES_DIR/'

# Chat Server Variables
chat_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
chat_server.bind(('127.0.0.1', CHAT_SERVER_PORT))
chat_server.listen()

clients = []
nicknames = []

file_server_socket = None

# represent message to be sent to client
def broadcast(message):
    for client in clients:
        client.send(message)


def handle(client):
    while True:
        try:
            #
            msg = message = client.recv(1024)
            if msg.decode('ascii').startswith('KICK'):
                if nicknames[clients.index(client)] == 'admin':
                    name_to_kick = msg.decode('ascii')[5:]
                    kick_user(name_to_kick)
                else:
                    client.send('Command was refused'.encode('ascii'))
            elif msg.decode('ascii').startswith('BAN'):
                if nicknames[clients.index(client)] == 'admin':
                    name_to_ban = msg.decode('ascii')[4:]
                    kick_user(name_to_ban)
                    with open('bans.txt', 'a') as f:
                        f.write(f'{name_to_ban}\n')
                    print(f'{name_to_ban} has been banned by an admin')
                else:
                    client.send('Command was refused'.encode('ascii'))
            else:
                broadcast(message)
        except:
            index = clients.index(client)
            clients.remove(client)
            client.close()
            nickname = nicknames[index]
            broadcast(f'{nickname} left the chat!'.encode('ascii'))
            nicknames.remove(nickname)
            break


def receive():
    global chat_server, clients, nicknames
    while True:
        client, address = chat_server.accept()
        print(f"Connected with {str(address)}")

        client.send('NICK'.encode('ascii'))
        nickname = client.recv(1024).decode('ascii')

        with open('bans.txt', 'r') as f:
            bans = f.readlines()

        if nickname + '\n' in bans:
            client.send('BAN'.encode('ascii'))
            client.close()
            continue

        if nickname == 'admin':
            client.send('PASS'.encode('ascii'))
            password = client.recv(1024).decode('ascii')

            if password != 'adminpass':
                client.send('REFUSE'.encode('ascii'))
                client.close()
                continue

        nicknames.append(nickname)
        clients.append(client)

        print(f'Nickname of the client is {nickname}!')
        broadcast(f'{nickname} joined the chat!'.encode('ascii'))
        client.send('Connected to the server!'.encode('ascii'))

        thread = threading.Thread(target=handle, args=(client,))
        thread.start()


def kick_user(name):
    if name in nicknames:
        name_index = nicknames.index(name)
        client_to_kick = clients[name_index]
        clients.remove(client_to_kick)
        client_to_kick.send('You were kicked by an admin'.encode('ascii'))
        client_to_kick.close()
        nicknames.remove(name)
        broadcast(f'{name} has been kicked by an admin'.encode('ascii'))


def file_server():
    # This code block checks if the directory specified by FILES_DIR exists. If it doesn't, it creates the directory.
    # FILES_DIR is assumed to be a global variable representing the directory path where files will be stored on the serve
    if not os.path.exists(FILES_DIR):
        os.makedirs(FILES_DIR)

    file_server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    file_server_socket.bind((SERVER_HOST, FILE_SERVER_PORT))
    file_server_socket.listen(5)

    print(f"File Server listening on {SERVER_HOST}:{FILE_SERVER_PORT}")

    while True:
        client_socket, client_address = file_server_socket.accept()
        print(f"Connection from {client_address}")
        # or each client connection, a new thread is created to handle communication with that client.
        # The handle_client function is passed as the target for the thread, and the client socket is passed as an argument.
        client_thread = threading.Thread(target=handle_client, args=(client_socket,))
        client_thread.start()


def handle_client(client_socket):
    while True:
        data = client_socket.recv(BUFFER_SIZE).decode()

        if not data:
            break

        command, *args = data.split()
        if command == 'LIST':
            files = os.listdir(FILES_DIR)
            file_list = '\n'.join(files)
            client_socket.sendall(file_list.encode())
        elif command == 'DOWNLOAD':
            filename = args[0]
            print(f"Client is requesting to download file '{filename}'")
            file_path = os.path.join(FILES_DIR, filename)
            if os.path.isfile(file_path):
                client_socket.sendall(b'OK')
                with open(file_path, 'rb') as file:
                    while True:
                        data = file.read(BUFFER_SIZE)
                        if not data:
                            break
                        client_socket.sendall(data)
                print(f"File '{filename}' sent to client successfully")
            else:
                client_socket.sendall(b'File not found')
        elif command == 'UPLOAD':
            filename = args[0]
            print(f"Client is uploading file '{filename}'")
            file_path = os.path.join(FILES_DIR, filename)
            with open(file_path, 'wb') as file:
                while True:
                    data = client_socket.recv(BUFFER_SIZE)
                    if not data:
                        break
                    file.write(data)
            print(f"File '{filename}' uploaded successfully")
            client_socket.sendall(b'File uploaded successfully')
        elif command == 'DELETE':
            filename = args[0]
            print(f"Client is requesting to delete file '{filename}'")
            file_path = os.path.join(FILES_DIR, filename)
            try:
                os.remove(file_path)
                print(f"File '{filename}' deleted successfully")
                client_socket.sendall(b'File deleted successfully')
            except FileNotFoundError:
                print(f"File '{filename}' not found")
        else:
            client_socket.sendall(b'Invalid command')

    client_socket.close()


def cleanup():
    global chat_server, file_server_socket
    if chat_server:
        chat_server.close()
    if file_server_socket:
        file_server_socket.close()


if __name__ == "__main__":
    try:
        chat_thread = threading.Thread(target=receive)
        file_thread = threading.Thread(target=file_server)

        chat_thread.start()
        file_thread.start()

        while True:
            pass
    except KeyboardInterrupt:
        print("\nServer is shutting down...")
        # function is called to close all server sockets and release resources.
        cleanup()
        # is called to exit the script with a status code of 0, indicating successful termination.
        sys.exit(0)

