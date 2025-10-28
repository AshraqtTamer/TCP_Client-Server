


import socket
import threading
import os

SERVER_HOST = '127.0.0.1'
SERVER_PORT_CHAT = 55555
SERVER_PORT_FILE = 12345
BUFFER_SIZE = 1024
FILES_DIR = 'FILES_DIR/'

nickname = input("Choose a nickname: ")
if nickname == 'admin':
    password = input("Enter admin's password: ")

chat_client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
chat_client.connect((SERVER_HOST, SERVER_PORT_CHAT))

file_client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
file_client.connect((SERVER_HOST, SERVER_PORT_FILE))

stop_chat_thread = False
stop_file_thread = False


def receive_chat():
    global stop_chat_thread
    while True:
        if stop_chat_thread:
            break
        try:
            # convert from bytes to ascii
            message = chat_client.recv(1024).decode('ascii')
            if message == "NICK":
                chat_client.send(nickname.encode('ascii'))
                next_message = chat_client.recv(1024).decode('ascii')
                if next_message == 'PASS':
                    chat_client.send(password.encode('ascii'))
                    if chat_client.recv(1024).decode('ascii') == 'REFUSE':
                        print("Wrong Admin Password!! - Connection as an admin has been refused.")
                        stop_chat_thread = True
                elif next_message == 'BAN':
                    print('Connection has been terminated because of a ban')
                    chat_client.close()
                    stop_chat_thread = True
            else:
                print(message)
        except:
            print("An error occurred!")
            chat_client.close()
            break


def write_chat():
    while True:
        if stop_chat_thread:
            break
        message = input("")

        if message.startswith('/'):
            process_command(message)
        else:
            send_message(message)


def process_command(message):
    global stop_chat_thread

    if message.lower().startswith('/kick'):
        if nickname == 'admin':
            chat_client.send(f'KICK {message[6:]}'.encode('ascii'))
        else:
            print("Only admins can kick users.")
    elif message.lower().startswith('/ban'):
        if nickname == 'admin':
            chat_client.send(f'BAN {message[5:]}'.encode('ascii'))
        else:
            print("Only admins can ban users.")
    elif message.lower() == '/list':
        list_files()
    elif message.lower().startswith('/download'):
        _, filename = message.split(maxsplit=1)
        download_file(filename.strip())
    elif message.lower().startswith('/upload'):
        _, filename = message.split(maxsplit=1)
        upload_file(filename.strip())
    elif message.lower().startswith('/delete'):
        _, filename = message.split(maxsplit=1)
        delete_file(filename.strip())
    elif message.lower() == '/exit':
        print("Client requested to exit. Closing connection.")
        stop_chat_thread = True
        stop_file_thread = True
        chat_client.close()
        file_client.close()
    else:
        print("Invalid command")




def send_message(message):
    formatted_message = f'{nickname}: {message}'
    chat_client.send(formatted_message.encode('ascii'))


def list_files():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client_socket:
        client_socket.connect((SERVER_HOST, SERVER_PORT_FILE))
        client_socket.sendall(b'LIST')
        data = client_socket.recv(BUFFER_SIZE).decode()
        print("Available files:")
        print(data)


def download_file(filename):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client_socket:
        try:
            client_socket.connect((SERVER_HOST, SERVER_PORT_FILE))
            client_socket.sendall(f'DOWNLOAD {filename}'.encode())
            response = client_socket.recv(BUFFER_SIZE).decode()
            if response == 'OK':
                with open(filename, 'wb') as file:
                    while True:
                        data = client_socket.recv(BUFFER_SIZE)
                        if not data:
                            break
                        file.write(data)

                print(f"File '{filename}' downloaded successfully")
            else:
                print(f"File '{filename}' not found on server")
        except Exception as e:
            print(f"An error occurred: {e}")


def upload_file(filename):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client_socket:
        client_socket.connect((SERVER_HOST, SERVER_PORT_FILE))
        client_socket.sendall(f'UPLOAD {filename}'.encode())
        with open(filename, 'rb') as file:
            while True:
                data = file.read(BUFFER_SIZE)
                if not data:
                    break
                client_socket.sendall(data)
        print(f"File '{filename}' uploaded successfully")


def delete_file(filename):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client_socket:
        client_socket.connect((SERVER_HOST, SERVER_PORT_FILE))
        client_socket.sendall(f'DELETE {filename}'.encode())
        response = client_socket.recv(BUFFER_SIZE).decode()
        print(response)


def receive_file():
    global stop_file_thread
    while True:
        if stop_file_thread:
            break
        try:
            data = file_client.recv(BUFFER_SIZE).decode()
            print(data)
        except Exception as e:
            print(f"An error occurred: {e}")
            break


def main():
    global stop_chat_thread, stop_file_thread

    chat_receive_thread = threading.Thread(target=receive_chat)
    chat_receive_thread.start()

    chat_write_thread = threading.Thread(target=write_chat)
    chat_write_thread.start()

    file_receive_thread = threading.Thread(target=receive_file)
    file_receive_thread.start()

    print("\nCommands:")
    print("1. (/list) to List files")
    print("2. (/download) to Download file <filename>")
    print("3. (/upload) to Upload file <filename>")
    print("4. (/delete) to Delete file <filename>")
    print("5. (/exit) to Exit")

    while True:
        if stop_chat_thread:
            break


if __name__ == "__main__":
    main()
