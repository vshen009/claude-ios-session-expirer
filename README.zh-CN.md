# Claude iOS Session Expirer

[English README](README.md)

一个最小化的 mitmproxy 修复工具，用于处理 Claude iOS/iPadOS App 卡在旧登录态的问题，例如一直显示：

```text
Something went wrong. Try again.
```

本工具只用于修复你自己设备上的本地残留登录状态。它不能解封账号，不能绕过地区限制，也不能绕过 Claude 的风控。

## 原理

当 Claude iOS App 持续携带旧的 session/cookie 启动时，它可能会一直请求旧账号状态，服务端返回错误后 App 仍然不回登录页。

这个代理会临时拦截 Claude/Anthropic 相关接口，并让 App 收到“登录已过期”的响应：

- 从请求 Cookie 中移除 `sessionKey` 和 `routingHint`
- 将 Claude API 响应改成 `401 Unauthorized`
- 返回 `session_expired` JSON 响应体
- 通过多条 `Set-Cookie` 删除 `sessionKey` 和 `routingHint`

这是一个激进修复模式。只建议短时间使用，回到登录页后必须立刻关闭代理并删除证书。

## 适用场景

适合：

- Claude iOS/iPadOS App 一直显示 `Something went wrong. Try again.`
- 删除重装 App 后仍无法回到登录页
- 旧账号被禁用/异常后，本地登录态残留导致新账号也无法登录
- 你有一台和 iPhone/iPad 在同一 Wi-Fi 下的电脑

不适合：

- 想解封被封禁账号
- 想绕过地区、风控或设备限制
- iPhone 只使用蜂窝网络，无法设置 Wi-Fi HTTP 代理
- 不愿意临时安装并信任本地 mitmproxy 证书

## 已验证的修复方式

最初只把下面这个接口改成 401 时，仍可能卡住：

```text
GET https://claude.ai/api/account? -> 401
```

实际成功的方式是扩大范围，让启动/认证相关接口都返回 session expired：

```text
claude.ai/api/*              -> 401 session_expired
a-api.anthropic.com/*        -> 401 session_expired
*.anthropic.com/api|v1 paths -> 401 session_expired
```

## 环境要求

- Windows 10/11、macOS 或 Linux
- Python 3
- iPhone/iPad 和电脑连接同一个 Wi-Fi
- iPhone/iPad 临时安装并信任 mitmproxy 证书

如果你使用 Windows + WSL，建议直接运行 Windows 脚本，不要在 WSL2 里跑代理。iPhone 通常不能直接访问 WSL2 内部监听端口，除非额外做端口转发和防火墙配置。

## Windows 快速开始

在仓库目录打开 PowerShell，运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-windows.ps1
```

第一次运行会自动创建 `.venv` 并安装 `mitmproxy==11.0.2`，可能需要几分钟。

启动后终端会打印类似：

```text
Server: 192.168.123.69
Port:   9091
Certificate URL on iPhone Safari: http://mitm.it
```

如果 Windows 防火墙弹窗，请允许专用网络访问。

## iPhone/iPad 操作步骤

1. 保持电脑上的代理脚本运行。
2. iPhone/iPad 打开：

```text
设置 > Wi-Fi > 当前 Wi-Fi > 配置代理 > 手动
```

3. 填入脚本打印的地址：

```text
服务器: <电脑局域网 IP>
端口: 9091
```

4. 在 iPhone/iPad Safari 打开：

```text
http://mitm.it
```

5. 下载并安装 iOS mitmproxy 证书描述文件。
6. 信任证书：

```text
设置 > 通用 > 关于本机 > 证书信任设置
```

打开 mitmproxy 证书的完全信任。

7. 从后台彻底划掉 Claude App。
8. 重新打开 Claude App。

## 成功标志

电脑终端应该出现类似日志：

```text
[claude-ios-expirer] SESSION_EXPIRED https://claude.ai/api/account? 403 -> 401
[claude-ios-expirer] SESSION_EXPIRED https://a-api.anthropic.com/v1/b 200 -> 401
```

如果修复成功，Claude App 会回到登录页。

## 成功后必须清理

回到登录页后立刻执行：

1. 在电脑终端按 `Ctrl+C` 停止代理，或运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\stop-windows.ps1
```

2. iPhone/iPad 将 Wi-Fi 代理改回关闭。
3. 删除 mitmproxy 证书描述文件：

```text
设置 > 通用 > VPN 与设备管理
```

4. 如果证书信任还在，关闭它：

```text
设置 > 通用 > 关于本机 > 证书信任设置
```

## macOS / Linux

可以运行：

```bash
bash scripts/start-linux-macos.sh
```

脚本会创建 `.venv`、安装 mitmproxy，并监听 `0.0.0.0:9091`。

## 修改端口

默认端口是 `9091`。

PowerShell：

```powershell
$env:PORT = "9092"
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-windows.ps1
```

Bash：

```bash
PORT=9092 bash scripts/start-linux-macos.sh
```

## 故障排查

### iPhone 打不开 `http://mitm.it`

检查：

- iPhone/iPad 和电脑是否在同一个 Wi-Fi
- Wi-Fi 代理里的 Server/Port 是否和脚本输出一致
- Windows 防火墙是否允许 Python/mitmproxy 访问专用网络
- 可以尝试换端口，例如 `9092`

### 终端只有 `CONNECT claude.ai`，没有 `request GET https://claude.ai/...`

通常是证书没有完全信任：

- 重新从 `http://mitm.it` 安装证书
- 去“证书信任设置”开启完全信任
- 杀掉 Claude App 后重新打开

### 日志已经有 `SESSION_EXPIRED ... -> 401`，但 App 仍然没回登录页

可以尝试：

- 保持代理开启，再彻底杀掉 Claude App 后打开
- 重启 iPhone，保持 Wi-Fi 代理开启，再打开 Claude 一次
- 如果仍失败，可能是账号、地区、设备校验或其它服务端状态导致，本地 session reset 不一定能解决

## 安全说明

这个工具会进行本地 HTTPS 中间人代理。只要 iPhone 信任了 mitmproxy 证书，并且 Wi-Fi 代理指向电脑，代理就有能力解密经过它的 HTTPS 流量。

请只在自己的设备上使用，只在可信电脑上运行，并且只在短暂修复期间开启。修复完成后务必关闭代理、删除证书、取消信任。

本项目不会上传、保存或收集 cookie。脚本只在本地终端打印请求和 rewrite 事件。

## 免责声明

本工具仅用于清理你自己 Claude iOS/iPadOS App 的本地残留登录态。使用风险自负。它不能解封账号，不能绕过风控，不能保证所有情况都能恢复。
