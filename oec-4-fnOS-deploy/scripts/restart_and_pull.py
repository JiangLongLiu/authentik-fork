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

workdir = '/vol1/docker/mycontainers/authentik'
proxy = 'http://192.168.123.222:7890'

# Step 1: Kill existing docker pull processes
print('[1/6] Killing existing docker pull processes...')
stdin, stdout, stderr = ssh.exec_command('pkill -f "docker pull" 2>/dev/null; pkill -f "docker compose pull" 2>/dev/null; sleep 2; echo done')
print(stdout.read().decode().strip())

# Step 2: Restart network
print('[2/6] Restarting network on remote host...')
stdin, stdout, stderr = ssh.exec_command('systemctl restart networking 2>/dev/null || systemctl restart NetworkManager 2>/dev/null || (ifdown eth0 2>/dev/null; ifup eth0 2>/dev/null) || echo "Trying nmcli..."; nmcli networking off 2>/dev/null; sleep 1; nmcli networking on 2>/dev/null; echo "Network restart attempted"')
output = stdout.read().decode().strip()
err = stderr.read().decode().strip()
print(f'Output: {output}')
if err:
    print(f'Stderr: {err}')

# Step 3: Wait 15 seconds
print('[3/6] Waiting 15 seconds for network to stabilize...')
time.sleep(15)

# Step 4: Verify network connectivity
print('[4/6] Verifying network connectivity...')
stdin, stdout, stderr = ssh.exec_command('ping -c 2 -W 3 192.168.123.222 && echo "PROXY_REACHABLE" || echo "PROXY_UNREACHABLE"')
output = stdout.read().decode().strip()
print(output)

# Step 5: Check proxy
print('[5/6] Testing proxy connectivity...')
stdin, stdout, stderr = ssh.exec_command('curl -sf --max-time 10 -x http://192.168.123.222:7890 https://ghcr.io/v2/ && echo "PROXY_OK" || echo "PROXY_FAIL"')
output = stdout.read().decode().strip()
print(f'Proxy test: {output}')

# Step 6: Start background docker compose pull
print('[6/6] Starting docker compose pull through proxy...')
pull_script = f"""#!/bin/bash
export HTTP_PROXY={proxy}
export HTTPS_PROXY={proxy}
export NO_PROXY=localhost,127.0.0.0/8,192.168.0.0/16
cd {workdir}
docker compose pull > /tmp/authentik-pull.log 2>&1
echo "Pull completed at $(date)" >> /tmp/authentik-pull.log
"""

sftp = ssh.open_sftp()
with sftp.file('/tmp/pull_authentik.sh', 'w') as f:
    f.write(pull_script)
sftp.close()

stdin, stdout, stderr = ssh.exec_command('chmod +x /tmp/pull_authentik.sh && nohup /tmp/pull_authentik.sh &\ndisown\necho "Background pull started"')
output = stdout.read().decode().strip()
print(output)

time.sleep(5)

# Verify
stdin, stdout, stderr = ssh.exec_command('ps aux | grep "docker compose pull" | grep -v grep')
result = stdout.read().decode().strip()
print(f'Pull process: {result if result else "Not found"}')

stdin, stdout, stderr = ssh.exec_command('tail -10 /tmp/authentik-pull.log 2>/dev/null')
print(f'Pull log:\n{stdout.read().decode()}')

ssh.close()
print('\nDone! Monitor with the monitor_pull.py script.')
