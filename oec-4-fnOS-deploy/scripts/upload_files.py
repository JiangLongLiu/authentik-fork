#!/usr/bin/env python3
"""
上传配置文件到远程主机
"""

import csv
import paramiko
import os
import sys

def read_credentials(csv_path):
    """从CSV文件读取凭证"""
    credentials = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            credentials.append({
                'host': row.get('IP地址') or row.get('host') or row.get('ip'),
                'username': row.get('用户名') or row.get('username') or row.get('user'),
                'password': row.get('密码') or row.get('password') or row.get('pass'),
                'port': int(row.get('SSH端口') or row.get('port') or row.get('ssh_port') or 22)
            })
    return credentials

def upload_file(sftp, local_path, remote_path):
    """上传文件到远程主机"""
    try:
        # 确保远程目录存在
        remote_dir = os.path.dirname(remote_path)
        try:
            sftp.stat(remote_dir)
        except FileNotFoundError:
            # 递归创建目录
            dirs = remote_dir.split('/')
            current = ''
            for d in dirs:
                if d:
                    current += '/' + d
                    try:
                        sftp.stat(current)
                    except FileNotFoundError:
                        sftp.mkdir(current)
        
        sftp.put(local_path, remote_path)
        print(f"✓ 上传成功: {local_path} -> {remote_path}")
        return True
    except Exception as e:
        print(f"✗ 上传失败: {local_path} -> {remote_path}")
        print(f"  错误: {e}")
        return False

def main():
    # 配置
    csv_path = r"E:\Qoder_workspace\authentik-fork\oec-4-fnOS-deploy\password.csv"
    local_config_dir = r"E:\Qoder_workspace\authentik-fork\oec-4-fnOS-deploy\configs"
    remote_base_dir = "/vol1/docker/mycontainers/authentik"
    
    # 需要上传的文件列表
    files_to_upload = [
        ("docker-compose.yml", "docker-compose.yml"),
        (".env", ".env"),
    ]
    
    # 读取凭证
    credentials = read_credentials(csv_path)
    if not credentials:
        print("错误: 未找到有效的凭证信息")
        sys.exit(1)
    
    cred = credentials[0]
    print(f"连接到 {cred['host']}:{cred['port']}...")
    
    # 建立SSH连接
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    
    try:
        ssh.connect(
            hostname=cred['host'],
            port=cred['port'],
            username=cred['username'],
            password=cred['password'],
            timeout=30
        )
        print("SSH连接成功!")
        
        # 创建SFTP客户端
        sftp = ssh.open_sftp()
        
        # 创建远程目录
        try:
            sftp.stat(remote_base_dir)
            print(f"远程目录已存在: {remote_base_dir}")
        except FileNotFoundError:
            print(f"创建远程目录: {remote_base_dir}")
            sftp.mkdir(remote_base_dir)
        
        # 上传文件
        success_count = 0
        for local_file, remote_file in files_to_upload:
            local_path = os.path.join(local_config_dir, local_file)
            remote_path = f"{remote_base_dir}/{remote_file}"
            
            if os.path.exists(local_path):
                if upload_file(sftp, local_path, remote_path):
                    success_count += 1
            else:
                print(f"⚠ 本地文件不存在: {local_path}")
        
        print(f"\n上传完成: {success_count}/{len(files_to_upload)} 个文件成功")
        
        # 关闭连接
        sftp.close()
        
    except Exception as e:
        print(f"连接失败: {e}")
        sys.exit(1)
    finally:
        ssh.close()

if __name__ == "__main__":
    main()
