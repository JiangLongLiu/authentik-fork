import paramiko, csv, os

os.chdir(r'e:\Qoder_workspace\authentik-fork\oec-4-fnOS-deploy')

with open('password.csv', encoding='utf-8') as f:
    reader = csv.reader(f)
    next(reader)
    row = next(reader)
    host, user, pwd, port = row[0], row[1], row[2], int(row[3])

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, port=port, username=user, password=pwd, timeout=15)

# Check container status
stdin, stdout, stderr = ssh.exec_command('cd /vol1/docker/mycontainers/authentik && docker compose ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"')
print('=== Container Status ===')
print(stdout.read().decode())

# HTTP health check
stdin, stdout, stderr = ssh.exec_command('curl -sf --max-time 10 -o /dev/null -w "%{http_code}" http://localhost:9080/ || echo "CONNECTING"')
print(f'HTTP 9080: {stdout.read().decode().strip()}')

# HTTPS health check  
stdin, stdout, stderr = ssh.exec_command('curl -skf --max-time 10 -o /dev/null -w "%{http_code}" https://localhost:9443/ || echo "CONNECTING"')
print(f'HTTPS 9443: {stdout.read().decode().strip()}')

# Check logs for errors
stdin, stdout, stderr = ssh.exec_command('cd /vol1/docker/mycontainers/authentik && docker compose logs server 2>&1 | tail -20')
print('\n=== Server Logs (last 20 lines) ===')
print(stdout.read().decode())

ssh.close()
