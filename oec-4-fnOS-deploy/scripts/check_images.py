import paramiko, csv, os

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

# Check docker images
stdin, stdout, stderr = ssh.exec_command('docker images --format "{{.Repository}}:{{.Tag}} {{.Size}}" | head -30')
print('=== Docker Images ===')
print(stdout.read().decode())

# Check running docker pull processes
stdin, stdout, stderr = ssh.exec_command('ps aux | grep "docker pull" | grep -v grep')
print('=== Running docker pull processes ===')
output = stdout.read().decode().strip()
print(output if output else 'None')

# Check docker compose processes
stdin, stdout, stderr = ssh.exec_command('ps aux | grep "docker compose" | grep -v grep')
print('=== Running docker compose processes ===')
output = stdout.read().decode().strip()
print(output if output else 'None')

ssh.close()
