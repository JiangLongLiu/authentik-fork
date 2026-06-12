# Authentik 部署进度记录

## 部署信息
- **目标主机**: oec-4-fnOS (192.168.123.54)
- **工作目录**: /vol1/docker/mycontainers/authentik
- **部署日期**: 2026-06-12

## 任务进度

### 1. 创建部署分支
- **状态**: 已完成
- **完成时间**: 2026-06-12 18:52
- **详情**: 从 main 分支创建 oec-4-fnOS-deploy 分支并切换

### 2. SSH 连接验证
- **状态**: 已完成
- **完成时间**: 2026-06-12 18:53
- **详情**: 
  - 远程主机: Linux oec-4-fnOS 6.18.18-trim aarch64
  - 磁盘空间: 207G 总空间，174G 可用（16% 使用率）
  - SSH 连接正常

### 3. 端口可用性检测
- **状态**: 已完成
- **完成时间**: 2026-06-12 18:55
- **详情**:
  - 9000: 已占用（选择 9080 作为 HTTP 端口）
  - 9443: 可用（HTTPS 端口）
  - 5432: 已占用（PostgreSQL 使用容器内部网络，不暴露端口）

### 4. 编写配置文件
- **状态**: 已完成
- **完成时间**: 2026-06-12 18:56
- **详情**: 
  - docker-compose.yml: 包含 PostgreSQL、Redis、authentik server、authentik worker
  - .env: 敏感信息已脱敏，端口配置为 9080(HTTP) / 9443(HTTPS)

### 5. 上传配置文件
- **状态**: 已完成
- **完成时间**: 2026-06-12 18:58
- **详情**: 2/2 文件上传成功
  - docker-compose.yml -> /vol1/docker/mycontainers/authentik/
  - .env -> /vol1/docker/mycontainers/authentik/

### 6. 拉取 Docker 镜像
- **状态**: 已完成
- **开始时间**: 2026-06-12 18:58
- **完成时间**: 2026-06-12 20:52
- **详情**: 
  - 使用代理 192.168.123.222:7890 拉取镜像
  - 镜像列表:
    - ✅ ghcr.io/goauthentik/server:2026.5.3（1.28GB，已拉取）
    - ✅ docker.io/library/postgres:16-alpine（272MB，已缓存）
    - ✅ docker.io/library/redis:7-alpine（39.5MB，已缓存）
- **拉取策略**: 
  1. 通过 HTTP 代理临时环境变量方式拉取
  2. 使用 systemd drop-in 配置 Docker daemon 级代理（因 shell HTTP_PROXY 不传递给 daemon）
  3. 拉取完成后自动清理所有代理配置（systemd drop-in + daemon.json + shell 环境变量）
- **关键发现**: Docker daemon 作为 systemd 服务运行，不继承 shell 环境变量中的 HTTP_PROXY。只有通过 systemd drop-in 配置的代理才能被 daemon 识别。
- **遇到的问题**: 
  - 首次拉取因网络中断失败（unexpected EOF），已重试
  - shell 环境变量方式拉取超时，升级到 systemd 代理后成功
  - 已优化为 docker-proxy-pull skill，包含慢速检测和自动清理

### 7. 启动容器
- **状态**: 已完成
- **完成时间**: 2026-06-12 20:52
- **详情**: 
  - 先清理 Docker daemon 代理配置（systemd drop-in + daemon.json）
  - 重启 Docker daemon
  - 执行 `docker compose up -d`
  - 4 个容器全部启动:
    - authentik-postgresql: healthy
    - authentik-redis: healthy
    - authentik-server: healthy（首次启动约 13 分钟完成数据库迁移）
    - authentik-worker: healthy

### 8. 验证部署
- **状态**: 已完成
- **完成时间**: 2026-06-12 21:04
- **详情**: 
  - HTTP 9080: 302（正常重定向到登录页）✅
  - HTTPS 9443: 302（正常重定向到登录页）✅
  - 所有容器健康检查通过 ✅
  - authentik server 日志显示:
    - `/-/health/live/` 健康检查正常响应
    - Outpost 连接正常
    - Brand TLS 证书更新正常
    - 仅有 `authentik.error-reporting.a7k.io` DNS 解析失败（Sentry 错误上报，离线环境正常）

### 9. 编写文档
- **状态**: 已完成
- **完成时间**: 2026-06-12 21:04
- **详情**: 
  - deployment-progress.md: 部署进度记录（已完成）
  - user-manual.md: 用户操作手册（已更新镜像拉取说明，补充了 Docker daemon 代理机制说明）

## 错误记录

### 错误 1: 镜像拉取中断
- **时间**: 2026-06-12 19:00
- **错误信息**: unexpected EOF
- **原因**: 网络连接不稳定，镜像拉取中断
- **解决方法**: 重新执行 docker compose pull，镜像已部分缓存，继续拉取

### 错误 2: Docker daemon 不识别 shell HTTP_PROXY
- **时间**: 2026-06-12 20:00
- **错误信息**: context deadline exceeded（docker pull 超时）
- **原因**: Docker daemon 作为 systemd 服务运行，不继承 shell 环境变量中的 HTTP_PROXY/HTTPS_PROXY
- **解决方法**: 通过 systemd drop-in 配置 daemon 级代理（/etc/systemd/system/docker.service.d/http-proxy.conf），重启 Docker daemon
- **经验总结**: 已优化为 docker-proxy-pull skill，自动检测慢速拉取并升级到 systemd 代理

### 错误 3: authentik server 启动时 NameResolutionError
- **时间**: 2026-06-12 21:04
- **错误信息**: Failed to resolve 'authentik.error-reporting.a7k.io' (Temporary failure in name resolution)
- **原因**: 离线环境无法解析 Sentry 错误上报域名（非必需）
- **影响**: 无影响，仅影响错误日志上报功能，不影响正常运行

## 端口分配表

| 服务 | 容器内部端口 | 主机映射端口 | 说明 |
|------|-------------|-------------|------|
| authentik HTTP | 9000 | 9080 | Web 管理界面 |
| authentik HTTPS | 9443 | 9443 | HTTPS 访问 |
| PostgreSQL | 5432 | 不暴露 | 仅容器内部网络 |
| Redis | 6379 | 不暴露 | 仅容器内部网络 |
