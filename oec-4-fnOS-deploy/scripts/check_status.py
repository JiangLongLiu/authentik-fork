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

# Check running processes
stdin, stdout, stderr = ssh.exec_command('ps aux | grep "docker compose pull\|docker pull" | grep -v grep')
print('Running pull processes:')
print(stdout.read().decode())

# Check docker images
stdin, stdout, stderr = ssh.exec_command('docker images --format "{{.Repository}}:{{.Tag}} {{.Size}}" | grep -E "authentik|postgres.*16-alpine|redis.*7-alpine"')
print('Current images:')
print(stdout.read().decode())

# Check pull log
stdin, stdout, stderr = ssh.exec_command('tail -20 /tmp/authentik-pull.log 2>/dev/null')
print('Pull log tail:')
print(stdout.read().decode())

ssh.close()
