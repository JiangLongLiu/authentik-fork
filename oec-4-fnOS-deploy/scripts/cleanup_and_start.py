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

# === Step 1: Clean up proxy settings ===
print('=' * 50)
print('[1] 清理 Docker 代理配置...')

# 1a. Delete systemd drop-in proxy configs
print('  清理 systemd drop-in...')
ssh.exec_command('rm -f /etc/systemd/system/docker.service.d/http-proxy.conf')
ssh.exec_command('rm -f /etc/systemd/system/docker.service.d/https-proxy.conf')
ssh.exec_command('rm -f /etc/systemd/system/docker.service.d/proxy.conf')
ssh.exec_command('find /etc/systemd/system/docker.service.d/ -maxdepth 0 -empty -exec rmdir {} \\; 2>/dev/null')

# 1b. Verify daemon.json (check for proxies field)
print('  检查 daemon.json...')
stdin, stdout, stderr = ssh.exec_command('cat /etc/docker/daemon.json 2>/dev/null || echo "{}"')
daemon_json = stdout.read().decode().strip()
print(f'  daemon.json: {daemon_json[:200]}')
if '"proxies"' in daemon_json:
    print('  发现 proxies 字段，清理中...')
    ssh.exec_command('''python3 -c "
import json
with open('/etc/docker/daemon.json') as f:
    config = json.load(f)
if 'proxies' in config:
    del config['proxies']
    with open('/etc/docker/daemon.json', 'w') as f:
        json.dump(config, f, indent=2)
    print('proxies removed')
else:
    print('no proxies')
"''')

# 1c. Restart Docker
print('  重启 Docker daemon...')
stdin, stdout, stderr = ssh.exec_command('systemctl daemon-reload && systemctl restart docker && sleep 5 && echo "Docker restarted"')
print(f'  {stdout.read().decode().strip()}')

# 1d. Verify proxy is cleared
stdin, stdout, stderr = ssh.exec_command('docker info 2>&1 | grep -i proxy || true')
proxy_output = stdout.read().decode().strip()
if proxy_output:
    print(f'  WARNING: 代理仍有残留: {proxy_output}')
else:
    print('  Docker 代理已完全清除!')

# === Step 2: Verify images ===
print('\n' + '=' * 50)
print('[2] 验证 Docker 镜像...')
stdin, stdout, stderr = ssh.exec_command('docker images --format "{{.Repository}}:{{.Tag}} {{.Size}}" | grep -E "authentik|postgres.*16-alpine|redis.*7-alpine"')
images = stdout.read().decode().strip()
print(images)

# === Step 3: Start containers ===
print('\n' + '=' * 50)
print('[3] 启动 authentik 容器...')
stdin, stdout, stderr = ssh.exec_command(f'cd {workdir} && docker compose up -d 2>&1')
output = stdout.read().decode().strip()
err = stderr.read().decode().strip()
print(output)
if err:
    print(f'Stderr: {err}')

# === Step 4: Wait and check status ===
print('\n' + '=' * 50)
print('[4] 等待容器启动...')
time.sleep(15)

stdin, stdout, stderr = ssh.exec_command(f'cd {workdir} && docker compose ps --format "table {{{{.Name}}}}\\t{{{{.Status}}}}\\t{{{{.Ports}}}}"')
print(stdout.read().decode())

# === Step 5: Health check ===
print('=' * 50)
print('[5] 健康检查...')
stdin, stdout, stderr = ssh.exec_command(f'cd {workdir} && docker compose ps --format "{{{{.Name}}}} {{{{.Status}}}}"')
containers = stdout.read().decode().strip()
print(containers)

# Check if HTTP port is accessible
stdin, stdout, stderr = ssh.exec_command('curl -sf --max-time 10 -o /dev/null -w "%{http_code}" http://localhost:9080/ || echo "FAILED"')
http_code = stdout.read().decode().strip()
print(f'HTTP 9080 响应: {http_code}')

ssh.close()
print('\n' + '=' * 50)
print('部署操作完成!')
print('=' * 50)
