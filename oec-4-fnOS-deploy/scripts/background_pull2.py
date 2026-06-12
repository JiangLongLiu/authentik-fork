import paramiko, csv, os, time, sys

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
proxy = 'http://192.168.123.222:7890'

# Step 1: Kill existing docker pull processes
print('[1] Killing existing docker pull processes...')
stdin, stdout, stderr = ssh.exec_command('pkill -f "docker pull" 2>/dev/null; pkill -f "docker compose pull" 2>/dev/null; sleep 2; echo done')
print(stdout.read().decode())

# Step 2: Create a shell script on remote host
print('[2] Creating pull script on remote host...')
pull_script = f"""#!/bin/bash
export HTTP_PROXY={proxy}
export HTTPS_PROXY={proxy}
export NO_PROXY=localhost,127.0.0.0/8,192.168.0.0/16
cd {workdir}
docker compose pull > /tmp/authentik-pull.log 2>&1
echo "Pull completed at $(date)" >> /tmp/authentik-pull.log
"""
# Write the script
sftp = ssh.open_sftp()
with sftp.file('/tmp/pull_authentik.sh', 'w') as f:
    f.write(pull_script)
sftp.close()
print('Script written to /tmp/pull_authentik.sh')

# Step 3: Execute in background using nohup + disown
print('[3] Starting background pull...')
cmd = 'chmod +x /tmp/pull_authentik.sh && nohup /tmp/pull_authentik.sh &\ndisown\necho "Background pull started"\n'
transport = ssh.get_transport()
channel = transport.open_session()
channel.exec_command(cmd)
time.sleep(3)
output = channel.recv(4096).decode('utf-8', errors='replace')
print(f'Output: {output}')

# Step 4: Wait a moment and check
time.sleep(10)

print('[4] Checking if pull is running...')
stdin, stdout, stderr = ssh.exec_command('ps aux | grep "docker compose pull" | grep -v grep; echo "---"; cat /tmp/authentik-pull.log 2>/dev/null | tail -20')
result = stdout.read().decode()
print(result)

ssh.close()
print('\nBackground pull started on remote host.')
print('Monitor with: ssh root@192.168.123.54 "tail -f /tmp/authentik-pull.log"')
