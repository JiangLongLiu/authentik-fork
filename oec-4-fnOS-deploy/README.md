# Authentik 部署到 oec-4-fnOS

## 项目概述

本项目用于将 [authentik](https://goauthentik.io/) 容器部署到 oec-4-fnOS 远程主机 (192.168.123.54)。

## 目录结构

```
oec-4-fnOS-deploy/
├── configs/                      # 配置文件
│   ├── docker-compose.yml        # Docker Compose 配置
│   └── .env                      # 环境变量（敏感信息）
├── docs/                         # 文档目录
│   ├── deployment-progress.md    # 部署进度记录
│   └── user-manual.md            # 用户操作手册（待生成）
├── scripts/                      # 脚本目录
│   ├── upload_files.py           # 文件上传脚本
│   └── deploy.sh                 # 部署脚本（待生成）
├── password.csv                  # 主机凭证（勿提交到 Git）
└── README.md                     # 本文件
```

## 访问信息

| 项目 | 值 |
|------|-----|
| HTTP 访问地址 | http://192.168.123.54:9080 |
| HTTPS 访问地址 | https://192.168.123.54:9443 |
| 默认管理员 | akadmin |
| 首次登录 | 需要通过 Web 界面设置密码 |

## 技术架构

```
┌─────────────────────────────────────────────────────────┐
│                  oec-4-fnOS (192.168.123.54)            │
│                  /vol1/docker/mycontainers/authentik    │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │ PostgreSQL  │  │    Redis     │  │ authentik     │  │
│  │  (16-alpine)│  │ (7-alpine)   │  │   server      │  │
│  │             │  │              │  │               │  │
│  └──────┬──────┘  └──────┬───────┘  └───────┬───────┘  │
│         │                │                  │           │
│         └────────────────┼──────────────────┘           │
│                          │                              │
│                   authentik-network                     │
│                                                         │
│  ┌─────────────────────────────────────────────────┐    │
│  │              authentik worker                    │    │
│  └─────────────────────────────────────────────────┘    │
│                                                         │
│  Ports: 9080 (HTTP), 9443 (HTTPS)                       │
└─────────────────────────────────────────────────────────┘
```

## 服务组件

| 服务 | 镜像 | 说明 |
|------|------|------|
| PostgreSQL | postgres:16-alpine | 数据库 |
| Redis | redis:7-alpine | 缓存 |
| authentik server | ghcr.io/goauthentik/server:2026.5.3 | 主服务 |
| authentik worker | ghcr.io/goauthentik/server:2026.5.3 | 后台任务处理 |

## 数据卷

| 本地路径 | 容器路径 | 说明 |
|---------|---------|------|
| ./data/postgresql | /var/lib/postgresql/data | 数据库数据 |
| ./data/redis | /data | Redis 数据 |
| ./data/media | /data/media | 媒体文件 |
| ./data/custom-templates | /data/templates | 自定义模板 |
| ./certs | /certs | 证书文件 |

## 常用命令

### 连接到远程主机
```bash
ssh root@192.168.123.54
```

### 进入工作目录
```bash
cd /vol1/docker/mycontainers/authentik
```

### 查看容器状态
```bash
docker compose ps
```

### 查看日志
```bash
docker compose logs -f
```

### 重启服务
```bash
docker compose restart
```

### 停止服务
```bash
docker compose down
```

### 更新并重启
```bash
docker compose pull
docker compose up -d
```

## 文档链接

- [部署进度记录](docs/deployment-progress.md) - 详细的部署步骤和进度
- [用户操作手册](docs/user-manual.md) - 完整的操作指南（部署完成后生成）

## 注意事项

1. **密码安全**: `.env` 文件包含敏感信息，请勿提交到 Git 仓库
2. **首次登录**: 部署完成后需要通过 Web 界面设置 akadmin 用户的密码
3. **代理配置**: 镜像拉取使用代理 192.168.123.222:7890
4. **端口冲突**: HTTP 端口使用 9080 避免与现有服务冲突
5. **数据备份**: 重要数据存储在 `./data/` 目录下，请定期备份
