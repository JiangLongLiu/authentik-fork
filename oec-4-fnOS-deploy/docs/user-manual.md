# Authentik 用户操作手册

## 1. 系统概述

### 1.1 什么是 authentik
authentik 是一个开源的身份提供商（IdP），支持 SAML、OAuth2/OIDC、LDAP、RADIUS 等协议，适用于现代化的单点登录（SSO）解决方案。

### 1.2 部署环境
| 项目 | 值 |
|------|-----|
| 主机名 | oec-4-fnOS |
| IP 地址 | 192.168.123.54 |
| 操作系统 | Linux aarch64 |
| 工作目录 | /vol1/docker/mycontainers/authentik |

## 2. 访问方式

### 2.1 Web 界面
- **HTTP**: http://192.168.123.54:9080
- **HTTPS**: https://192.168.123.54:9443

### 2.2 初始登录
1. 打开浏览器访问 http://192.168.123.54:9080
2. 系统会提示设置 `akadmin` 用户的密码
3. 设置密码后即可登录管理界面

### 2.3 默认管理员账户
| 项目 | 值 |
|------|-----|
| 用户名 | akadmin |
| 密码 | 首次登录时设置 |

## 3. 日常操作

### 3.1 连接到服务器
```bash
ssh root@192.168.123.54
```

### 3.2 进入工作目录
```bash
cd /vol1/docker/mycontainers/authentik
```

### 3.3 查看服务状态
```bash
docker compose ps
```
输出示例：
```
NAME                 STATUS          PORTS
authentik-postgresql running (healthy)
authentik-redis      running (healthy)
authentik-server     running         0.0.0.0:9080->9000/tcp, 0.0.0.0:9443->9443/tcp
authentik-worker     running
```

### 3.4 查看日志
```bash
# 查看所有服务日志
docker compose logs -f

# 查看特定服务日志
docker compose logs -f server
docker compose logs -f worker
docker compose logs -f postgresql
```

### 3.5 重启服务
```bash
# 重启所有服务
docker compose restart

# 重启特定服务
docker compose restart server
```

### 3.6 停止服务
```bash
docker compose down
```

### 3.7 启动服务
```bash
docker compose up -d
```

## 4. 更新升级

### 4.1 更新镜像
```bash
cd /vol1/docker/mycontainers/authentik

# 拉取最新镜像
docker compose pull

# 重启服务
docker compose up -d
```

> **注意**：如果远程主机无法直接访问外网 registry（如 ghcr.io），需要通过代理拉取。
> Shell 级别的 `HTTP_PROXY` 环境变量**不会传递给 Docker daemon**（daemon 作为 systemd 服务运行），
> 必须通过 systemd drop-in 配置 daemon 级代理。
> 推荐使用 `docker-proxy-pull` skill 自动处理（包含代理诊断、慢速检测、自动升级和清理）。

### 4.2 修改配置
1. 编辑 `.env` 文件修改环境变量
2. 重启服务使配置生效
```bash
docker compose down
docker compose up -d
```

## 5. 数据备份

### 5.1 备份数据库
```bash
# 导出 PostgreSQL 数据库
docker compose exec postgresql pg_dump -U authentik authentik > backup_$(date +%Y%m%d).sql
```

### 5.2 备份数据目录
```bash
# 备份整个数据目录
tar -czf authentik_data_$(date +%Y%m%d).tar.gz ./data/
```

### 5.3 恢复数据库
```bash
# 导入数据库
cat backup_20260612.sql | docker compose exec -T postgresql psql -U authentik authentik
```

## 6. 故障排除

### 6.1 服务无法启动
```bash
# 检查日志
docker compose logs

# 检查磁盘空间
df -h /vol1

# 检查端口占用
netstat -tlnp | grep -E '9080|9443'
```

### 6.2 数据库连接失败
```bash
# 检查 PostgreSQL 状态
docker compose exec postgresql pg_isready -U authentik

# 检查数据库日志
docker compose logs postgresql
```

### 6.3 Web 界面无法访问
```bash
# 检查 server 容器状态
docker compose ps server

# 检查 server 日志
docker compose logs server

# 检查端口映射
docker compose port server 9000
```

### 6.4 容器健康检查失败
```bash
# 检查健康检查状态
docker inspect --format='{{.State.Health.Status}}' authentik-postgresql
docker inspect --format='{{.State.Health.Status}}' authentik-redis
```

## 7. 常见问题

### Q1: 忘记管理员密码怎么办？
A: 可以通过命令行重置密码：
```bash
docker compose exec server ak create_admin_group
docker compose exec server ak reset_admin_password
```

### Q2: 如何配置 SMTP 邮件服务？
A: 在 `.env` 文件中添加以下配置：
```env
AUTHENTIK_EMAIL__HOST=smtp.example.com
AUTHENTIK_EMAIL__PORT=587
AUTHENTIK_EMAIL__USERNAME=your_email@example.com
AUTHENTIK_EMAIL__PASSWORD=your_password
AUTHENTIK_EMAIL__USE_TLS=true
AUTHENTIK_EMAIL__FROM=authentik@example.com
```
然后重启服务。

### Q3: 如何配置自定义域名？
A: 需要在 `.env` 中设置：
```env
AUTHENTIK_HOST=authentik.yourdomain.com
```
并配置反向代理（如 Nginx）。

### Q4: 如何查看数据库大小？
```bash
docker compose exec postgresql psql -U authentik -d authentik -c "SELECT pg_database_size('authentik');"
```

## 8. 安全建议

1. **定期更新**: 保持 authentik 和相关组件更新到最新版本
2. **强密码**: 使用强密码并定期更换
3. **HTTPS**: 生产环境建议使用 HTTPS 访问
4. **防火墙**: 只开放必要的端口
5. **备份**: 定期备份数据库和配置文件
6. **监控**: 设置监控和告警机制

## 9. 获取帮助

- 官方文档: https://docs.goauthentik.io/
- GitHub: https://github.com/goauthentik/authentik
- 社区: https://goauthentik.io/discord
