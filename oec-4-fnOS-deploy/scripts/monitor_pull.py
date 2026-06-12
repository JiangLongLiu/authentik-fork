import paramiko, csv, os, time, sys

os.chdir(r'e:\Qoder_workspace\authentik-fork\oec-4-fnOS-deploy')

with open('password.csv', encoding='utf-8') as f:
    reader = csv.reader(f)
    next(reader)
    row = next(reader)
    host, user, pwd, port = row[0], row[1], row[2], int(row[3])

def ssh_connect():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(host, port=port, username=user, password=pwd, timeout=15)
    return ssh

def check_status():
    ssh = ssh_connect()
    
    # Check if docker compose pull is still running
    stdin, stdout, stderr = ssh.exec_command('ps aux | grep "docker compose pull" | grep -v grep | wc -l')
    running = int(stdout.read().decode().strip())
    
    # Check pull log tail
    stdin, stdout, stderr = ssh.exec_command('tail -30 /tmp/authentik-pull.log 2>/dev/null')
    log = stdout.read().decode()
    
    # Check docker images for authentik
    stdin, stdout, stderr = ssh.exec_command('docker images --format "{{.Repository}}:{{.Tag}} {{.Size}}" | grep -E "authentik|postgres.*16-alpine|redis.*7-alpine"')
    images = stdout.read().decode()
    
    ssh.close()
    return running, log, images

# Monitor loop
max_wait = 900  # 15 minutes
start = time.time()
check_interval = 30  # 30 seconds

print(f'Monitoring docker compose pull on {host}...')
print(f'Max wait: {max_wait}s, check interval: {check_interval}s')
print('=' * 60)

while time.time() - start < max_wait:
    try:
        running, log, images = check_status()
        elapsed = int(time.time() - start)
        
        print(f'\n[{elapsed}s] Pull running: {running > 0}')
        print(f'Images:\n{images}')
        
        # Show last few lines of log (non-duplicate)
        lines = log.strip().split('\n')
        # Get unique last lines
        unique_lines = []
        for line in reversed(lines):
            stripped = line.strip()
            if stripped and stripped not in unique_lines:
                unique_lines.append(stripped)
            if len(unique_lines) >= 10:
                break
        if unique_lines:
            print(f'Recent log ({len(unique_lines)} unique lines):')
            for line in reversed(unique_lines):
                print(f'  {line}')
        
        # Check if pull completed
        if running == 0:
            if 'authentik' in images:
                print('\n✅ Docker compose pull completed successfully!')
                print(f'All images:\n{images}')
                sys.exit(0)
            else:
                # Maybe it failed
                print('\n❌ Pull process ended but authentik image not found!')
                print('Full log:')
                ssh = ssh_connect()
                stdin, stdout, stderr = ssh.exec_command('cat /tmp/authentik-pull.log')
                print(stdout.read().decode())
                ssh.close()
                sys.exit(1)
        
        time.sleep(check_interval)
    except Exception as e:
        print(f'Error checking status: {e}')
        time.sleep(check_interval)

print('\n⏰ Timeout reached! Pull still running.')
sys.exit(2)
