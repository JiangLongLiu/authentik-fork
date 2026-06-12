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

workdir = '/vol1/docker/mycontainers/authentik'

# Kill any existing docker pull processes
print('Killing existing docker pull processes...')
ssh.exec_command('pkill -f "docker pull" 2>/dev/null; pkill -f "docker compose pull" 2>/dev/null')
time.sleep(3)

# Start docker compose pull in background on remote host via nohup
proxy = 'http://192.168.123.222:7890'
cmd = f'''cd {workdir} && \
nohup env HTTP_PROXY={proxy} HTTPS_PROXY={proxy} NO_PROXY=localhost,127.0.0.0/8,192.168.0.0/16 \
docker compose pull > /tmp/authentik-pull.log 2>&1 &
echo "PID: $!"
'''
print('Starting background docker compose pull on remote host...')
stdin, stdout, stderr = ssh.exec_command(cmd)
print('STDOUT:', stdout.read().decode())
print('STDERR:', stderr.read().decode())

time.sleep(5)

# Verify the process is running
stdin, stdout, stderr = ssh.exec_command('ps aux | grep "docker compose pull" | grep -v grep')
result = stdout.read().decode().strip()
print(f'Docker compose pull process: {result if result else "Not found"}')

# Show current log
stdin, stdout, stderr = ssh.exec_command('cat /tmp/authentik-pull.log 2>/dev/null')
print(f'Pull log:\n{stdout.read().decode()[:2000]}')

ssh.close()
print('\nBackground pull started. Will check status periodically.')
