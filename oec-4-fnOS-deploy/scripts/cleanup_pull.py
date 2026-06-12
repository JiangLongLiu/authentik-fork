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

# Kill the duplicate from first script, keep the second one
print('Killing duplicate docker compose pull process (PID 9598)...')
ssh.exec_command('kill 9598 2>/dev/null; kill 9599 2>/dev/null')
time.sleep(2)

# Check remaining process
stdin, stdout, stderr = ssh.exec_command('ps aux | grep "docker compose pull" | grep -v grep')
print('Remaining processes:')
print(stdout.read().decode())

ssh.close()
print('Cleanup done.')
