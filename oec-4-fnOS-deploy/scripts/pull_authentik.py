import paramiko, csv, os, time

os.chdir(r'e:\Qoder_workspace\authentik-fork\oec-4-fnOS-deploy')

# Load credentials
with open('password.csv', encoding='utf-8') as f:
    reader = csv.reader(f)
    next(reader)
    row = next(reader)
    host, user, pwd, port = row[0], row[1], row[2], int(row[3])

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, port=port, username=user, password=pwd, timeout=15)

# First, kill any stale docker pull processes
print('Killing stale docker pull processes...')
ssh.exec_command('pkill -f "docker pull" 2>/dev/null; pkill -f "docker-compose pull" 2>/dev/null; pkill -f "docker compose pull" 2>/dev/null')
time.sleep(2)

# Pull authentik server image through proxy
image = 'ghcr.io/goauthentik/server:2026.5.3'
proxy = 'http://192.168.123.222:7890'
cmd = f'HTTP_PROXY={proxy} HTTPS_PROXY={proxy} NO_PROXY=localhost,127.0.0.0/8,192.168.0.0/16 docker pull {image}'

print(f'Pulling {image} through proxy {proxy}...')
print(f'Command: {cmd}')
print('This may take several minutes...')

# Use exec_command with a long timeout - we need transport-level timeout
transport = ssh.get_transport()
channel = transport.open_session()
channel.exec_command(cmd)

# Read output in chunks
output = b''
start_time = time.time()
timeout = 600  # 10 minutes timeout

while True:
    if channel.recv_ready():
        chunk = channel.recv(4096)
        if chunk:
            output += chunk
            text = chunk.decode('utf-8', errors='replace')
            print(text, end='', flush=True)
    
    if channel.recv_stderr_ready():
        chunk = channel.recv_stderr(4096)
        if chunk:
            text = chunk.decode('utf-8', errors='replace')
            print(text, end='', flush=True)
    
    if channel.exit_status_ready():
        # Read remaining output
        while channel.recv_ready():
            chunk = channel.recv(4096)
            if chunk:
                output += chunk
                print(chunk.decode('utf-8', errors='replace'), end='', flush=True)
        while channel.recv_stderr_ready():
            chunk = channel.recv_stderr(4096)
            if chunk:
                print(chunk.decode('utf-8', errors='replace'), end='', flush=True)
        break
    
    if time.time() - start_time > timeout:
        print('\nTimeout reached!')
        channel.close()
        ssh.close()
        exit(1)
    
    time.sleep(0.5)

exit_code = channel.recv_exit_status()
print(f'\nExit code: {exit_code}')

# Verify the image
stdin, stdout, stderr = ssh.exec_command(f'docker images --format "{{{{.Repository}}}}:{{{{.Tag}}}}" | grep authentik')
result = stdout.read().decode().strip()
print(f'Verification - authentik images: {result}')

ssh.close()

if exit_code == 0 and 'authentik' in result:
    print('SUCCESS: authentik server image pulled successfully!')
else:
    print(f'FAILED: Exit code {exit_code}, image not found')
    exit(1)
