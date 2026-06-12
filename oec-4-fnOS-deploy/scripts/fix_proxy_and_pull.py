import paramiko, csv, os, time

os.chdir(r'e:\Qoder_workspace\authentik-fork\oec-4-fnOS-deploy')

with open('password.csv', encoding='utf-8') as f:
    reader = csv.reader(f)
    next(reader)
    row = next(reader)
    host, user, pwd, port = row[0], row[1], row[2], int(row[3])

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, port=port, username=user, password=pwd, timeout=15)

# Check current proxy config
print('=== Current Docker proxy config ===')
stdin, stdout, stderr = ssh.exec_command('cat /etc/systemd/system/docker.service.d/http-proxy.conf 2>/dev/null')
print(stdout.read().decode() or 'File not found')

print('\n=== Docker info proxy ===')
stdin, stdout, stderr = ssh.exec_command('docker info 2>&1 | grep -i proxy')
print(stdout.read().decode().strip() or 'No proxy shown')

# Write the proxy config properly using SFTP
print('\n=== Writing proxy config via SFTP ===')
proxy_content = '''[Service]
Environment="HTTP_PROXY=http://192.168.123.222:7890"
Environment="HTTPS_PROXY=http://192.168.123.222:7890"
Environment="NO_PROXY=localhost,127.0.0.0/8,192.168.0.0/16"
'''

sftp = ssh.open_sftp()
# Create directory first
ssh.exec_command('mkdir -p /etc/systemd/system/docker.service.d')
time.sleep(1)

with sftp.file('/etc/systemd/system/docker.service.d/http-proxy.conf', 'w') as f:
    f.write(proxy_content)
sftp.close()
print('Config written via SFTP')

# Verify the file
stdin, stdout, stderr = ssh.exec_command('cat /etc/systemd/system/docker.service.d/http-proxy.conf')
print(f'Verified content:\n{stdout.read().decode()}')

# Reload and restart Docker
print('\n=== Restarting Docker with proxy ===')
stdin, stdout, stderr = ssh.exec_command('systemctl daemon-reload && systemctl restart docker && sleep 5 && echo "Docker restarted"')
print(stdout.read().decode().strip())

# Check proxy is now in docker info
stdin, stdout, stderr = ssh.exec_command('docker info 2>&1 | grep -i proxy')
print(f'Docker proxy: {stdout.read().decode().strip()}')

# Test pull
print('\n=== Testing pull ===')
transport = ssh.get_transport()
channel = transport.open_session()
channel.exec_command('docker pull ghcr.io/goauthentik/server:2026.5.3')

start_time = time.time()
timeout = 30

while time.time() - start_time < timeout:
    if channel.recv_ready():
        chunk = channel.recv(4096)
        if chunk:
            print(chunk.decode('utf-8', errors='replace'), end='', flush=True)
    if channel.recv_stderr_ready():
        chunk = channel.recv_stderr(4096)
        if chunk:
            print(chunk.decode('utf-8', errors='replace'), end='', flush=True)
    if channel.exit_status_ready():
        break
    time.sleep(0.5)

# Read remaining output
while channel.recv_ready():
    chunk = channel.recv(4096)
    if chunk:
        print(chunk.decode('utf-8', errors='replace'), end='', flush=True)
while channel.recv_stderr_ready():
    chunk = channel.recv_stderr(4096)
    if chunk:
        print(chunk.decode('utf-8', errors='replace'), end='', flush=True)

exit_code = channel.recv_exit_status()
print(f'\nExit code: {exit_code}')

ssh.close()
