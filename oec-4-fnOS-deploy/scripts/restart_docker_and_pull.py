import paramiko, csv, os, time

os.chdir(r'e:\Qoder_workspace\authentik-fork\oec-4-fnOS-deploy')

with open('password.csv', encoding='utf-8') as f:
    reader = csv.reader(f)
    next(reader)
    row = next(reader)
    host, user, pwd, port = row[0], row[1], row[2], int(row[3])

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, port=port, username=user, password=pwd, timeout=30)

proxy = 'http://192.168.123.222:7890'
image = 'ghcr.io/goauthentik/server:2026.5.3'

# Step 1: Check Docker daemon proxy settings
print('[1] Checking Docker daemon proxy settings...')
stdin, stdout, stderr = ssh.exec_command('docker info 2>&1 | grep -i proxy')
print(stdout.read().decode().strip() or 'No proxy configured in daemon')

stdin, stdout, stderr = ssh.exec_command('cat /etc/docker/daemon.json 2>/dev/null')
print(f'daemon.json: {stdout.read().decode().strip() or "Not found"}')

# Step 2: Restart Docker daemon
print('\n[2] Restarting Docker daemon...')
stdin, stdout, stderr = ssh.exec_command('systemctl restart docker 2>/dev/null || service docker restart 2>/dev/null; sleep 5; echo "Docker restarted"')
print(stdout.read().decode().strip())

# Step 3: Wait for Docker to be ready
print('\n[3] Waiting for Docker to be ready...')
stdin, stdout, stderr = ssh.exec_command('until docker info > /dev/null 2>&1; do sleep 1; done; echo "Docker ready"')
print(stdout.read().decode().strip())

# Step 4: Test proxy connectivity
print('\n[4] Testing proxy...')
stdin, stdout, stderr = ssh.exec_command(f'curl -v --max-time 15 -x {proxy} https://ghcr.io/v2/ 2>&1 | grep -E "HTTP/|Connection established|errors"')
print(stdout.read().decode().strip())

# Step 5: Pull authentik server image directly
print(f'\n[5] Pulling {image} directly...')
pull_cmd = f'HTTP_PROXY={proxy} HTTPS_PROXY={proxy} NO_PROXY=localhost,127.0.0.0/8,192.168.0.0/16 docker pull {image}'

# Use exec_command with long timeout
transport = ssh.get_transport()
channel = transport.open_session()
channel.exec_command(pull_cmd)

output = b''
start_time = time.time()
timeout = 600  # 10 minutes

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

# Verify
stdin, stdout, stderr = ssh.exec_command(f'docker images --format "{{{{.Repository}}}}:{{{{.Tag}}}}" | grep authentik')
result = stdout.read().decode().strip()
print(f'Verification: {result}')

ssh.close()

if exit_code == 0 and 'authentik' in result:
    print('SUCCESS!')
else:
    print(f'FAILED with exit code {exit_code}')
    exit(1)
