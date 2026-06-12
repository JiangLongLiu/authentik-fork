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

# Step 1: Create systemd drop-in for Docker proxy
print('[1] Creating systemd proxy configuration...')
commands = [
    'mkdir -p /etc/systemd/system/docker.service.d',
    '''cat > /etc/systemd/system/docker.service.d/http-proxy.conf << 'EOF'
[Service]
Environment="HTTP_PROXY=http://192.168.123.222:7890"
Environment="HTTPS_PROXY=http://192.168.123.222:7890"
Environment="NO_PROXY=localhost,127.0.0.0/8,192.168.0.0/16"
EOF''',
    'systemctl daemon-reload',
    'systemctl restart docker',
    'sleep 5',
    'docker info 2>&1 | grep -i proxy',
    'echo "Docker proxy configured and restarted"'
]
full_cmd = ' && '.join(commands)
stdin, stdout, stderr = ssh.exec_command(full_cmd)
print(stdout.read().decode().strip())
err = stderr.read().decode().strip()
if err:
    print(f'Stderr: {err}')

# Step 2: Wait for Docker to be ready
print('\n[2] Waiting for Docker to be ready...')
stdin, stdout, stderr = ssh.exec_command('until docker info > /dev/null 2>&1; do sleep 1; done; echo "Docker ready"')
print(stdout.read().decode().strip())

# Step 3: Pull authentik server image
print(f'\n[3] Pulling {image}...')
transport = ssh.get_transport()
channel = transport.open_session()
channel.exec_command(f'docker pull {image}')

output = b''
start_time = time.time()
timeout = 600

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

# Step 4: Verify
print('\n[4] Verifying...')
stdin, stdout, stderr = ssh.exec_command('docker images --format "{{.Repository}}:{{.Tag}} {{.Size}}" | grep -E "authentik|postgres.*16-alpine|redis.*7-alpine"')
print(stdout.read().decode())

# Step 5: Pull postgres and redis if needed
print('\n[5] Pulling remaining images...')
stdin, stdout, stderr = ssh.exec_command('docker pull docker.io/library/postgres:16-alpine 2>&1')
print(stdout.read().decode()[:500])

stdin, stdout, stderr = ssh.exec_command('docker pull docker.io/library/redis:7-alpine 2>&1')
print(stdout.read().decode()[:500])

# Final verification
print('\n[6] Final verification...')
stdin, stdout, stderr = ssh.exec_command('docker images --format "{{.Repository}}:{{.Tag}} {{.Size}}" | grep -E "authentik|postgres.*16-alpine|redis.*7-alpine"')
images = stdout.read().decode().strip()
print(images)

ssh.close()

if 'authentik' in images and 'postgres:16-alpine' in images and 'redis:7-alpine' in images:
    print('\nSUCCESS: All required images are available!')
else:
    print('\nWARNING: Some images may still be missing')
