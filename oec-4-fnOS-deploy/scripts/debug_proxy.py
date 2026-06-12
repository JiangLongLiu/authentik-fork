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

# Detailed proxy test
print('=== Detailed proxy test ===')
stdin, stdout, stderr = ssh.exec_command('curl -v --max-time 15 -x http://192.168.123.222:7890 https://ghcr.io/v2/ 2>&1')
print(stdout.read().decode())

# Test proxy port
print('\n=== Proxy port test ===')
stdin, stdout, stderr = ssh.exec_command('nc -zv -w 5 192.168.123.222 7890 2>&1')
print(stdout.read().decode())

# Test simple HTTP through proxy
print('\n=== HTTP proxy test ===')
stdin, stdout, stderr = ssh.exec_command('curl -v --max-time 10 -x http://192.168.123.222:7890 http://httpbin.org/ip 2>&1')
print(stdout.read().decode()[:1000])

ssh.close()
