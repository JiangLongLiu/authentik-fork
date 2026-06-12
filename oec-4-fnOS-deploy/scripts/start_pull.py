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

workdir = '/vol1/docker/mycontainers/authentik'
proxy = 'http://192.168.123.222:7890'

# Kill any existing processes
print('[1] Killing existing docker pull processes...')
ssh.exec_command('pkill -f "docker pull" 2>/dev/null; pkill -f "docker compose pull" 2>/dev/null')
time.sleep(3)

# Start pull
print('[2] Starting docker compose pull...')
pull_script = f"""#!/bin/bash
export HTTP_PROXY={proxy}
export HTTPS_PROXY={proxy}
export NO_PROXY=localhost,127.0.0.0/8,192.168.0.0/16
cd {workdir}
echo "Starting pull at $(date)" > /tmp/authentik-pull.log
docker compose pull >> /tmp/authentik-pull.log 2>&1
echo "Pull completed at $(date)" >> /tmp/authentik-pull.log
"""

sftp = ssh.open_sftp()
with sftp.file('/tmp/pull_authentik.sh', 'w') as f:
    f.write(pull_script)
sftp.close()

ssh.exec_command('chmod +x /tmp/pull_authentik.sh && nohup /tmp/pull_authentik.sh &\ndisown')
time.sleep(5)

# Verify
print('[3] Verifying...')
stdin, stdout, stderr = ssh.exec_command('ps aux | grep "docker compose pull" | grep -v grep')
result = stdout.read().decode().strip()
print(f'Pull process: {result if result else "Not found"}')

stdin, stdout, stderr = ssh.exec_command('tail -10 /tmp/authentik-pull.log 2>/dev/null')
print(f'Pull log:\n{stdout.read().decode()}')

ssh.close()
print('\nPull started! Use monitor_pull.py to track progress.')
