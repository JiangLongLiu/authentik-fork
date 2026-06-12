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

# Kill existing process
print('[1] Killing existing docker compose pull...')
ssh.exec_command('kill 11288 2>/dev/null; pkill -f "docker compose pull" 2>/dev/null')
time.sleep(3)

# Test proxy
print('[2] Testing proxy...')
stdin, stdout, stderr = ssh.exec_command('curl -sf --max-time 15 -x http://192.168.123.222:7890 https://ghcr.io/v2/ 2>&1; echo "EXIT:$?"')
result = stdout.read().decode().strip()
print(f'Proxy test result: {result}')

if 'EXIT:0' in result:
    print('[3] Proxy working! Starting pull...')
    workdir = '/vol1/docker/mycontainers/authentik'
    proxy = 'http://192.168.123.222:7890'
    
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
    
    stdin, stdout, stderr = ssh.exec_command('ps aux | grep "docker compose pull" | grep -v grep')
    print(f'Pull process: {stdout.read().decode().strip()}')
else:
    print('[3] Proxy still not working. Waiting 30 seconds and retrying...')
    time.sleep(30)
    
    stdin, stdout, stderr = ssh.exec_command('curl -sf --max-time 15 -x http://192.168.123.222:7890 https://ghcr.io/v2/ 2>&1; echo "EXIT:$?"')
    result = stdout.read().decode().strip()
    print(f'Proxy test result (retry): {result}')
    
    if 'EXIT:0' in result:
        print('Proxy recovered! Starting pull...')
        workdir = '/vol1/docker/mycontainers/authentik'
        proxy = 'http://192.168.123.222:7890'
        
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
        
        stdin, stdout, stderr = ssh.exec_command('ps aux | grep "docker compose pull" | grep -v grep')
        print(f'Pull process: {stdout.read().decode().strip()}')
    else:
        print('Proxy still not available. May need to restart the proxy service on 192.168.123.222.')

ssh.close()
