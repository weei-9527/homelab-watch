# Homelab Watch 0.1.0 · P0

面向 Xiaomi Watch S4 的低功耗腕上终端。当前为源代码原型，不是已编译、已签名或已上表验证的 RPK。没有部署到现有 NAS，也没有连接真实 HA。

## 运行网关

Python 3.10+，无第三方依赖。默认监听 127.0.0.1:8765；仅通过私有网络中的 HTTPS 反向代理访问，不直接暴露公网。

```sh
cd gateway
cp config.example.json config.json
# 编辑 config.json：为四个服务填写真实健康检查 URL；首次不配置 scenes
export WATCH_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python3 server.py
```

将 WATCH_TOKEN 安全保存到本地密码管理器，不要提交。配置 HTTPS 反向代理（可信证书、限流、私网 ACL），映射到网关。使用同一手机网络测试 /v1/status（Authorization: Bearer WATCH_TOKEN）。HTTP 探测只代表配置的端点可达，不代表所有服务功能正常；异常显示未知。当前不接 Kuma API、NAS 性能指标或 Hermes 任务 API，只查询四个服务的 HTTP 健康端点。

场景控制默认关闭：验证只读连接后，在网关 config.json 中加入 "scenes":{"home":"scene.实际实体ID"}，通过本地环境变量 HA_TOKEN 设置 HA 凭据。建议使用隔离的 HA 用户；HA 权限模型未必支持精细场景级权限，所以服务端白名单仍然必需。不启用公网访问。手表端只有网关专用令牌，令牌仍可能从 RPK 提取；不要写入 HA 长期令牌，不分发带令牌的 RPK。正式版应进一步将只读和控制凭据分离。HTTPS 可达性依赖手机网络代理及固件，必须真机验证。

## 构建手表端

1. 参照官方 https://iot.mi.com/vela/quickapp/zh/tools/toolkit/start.html ，用 npm create aiot 创建 watch 类型项目，选择 UX 模板，安装模板声明的依赖。
2. 备份模板，把本仓库 watch/src 覆盖到模板 src。保留模板的 package.json、工具链和签名配置。将 config.example.js 复制为 config.js，在本地填入 HTTPS baseUrl 和专用 token；初次 scenesEnabled: false。
3. 按模板构建命令编译，检查生成的 RPK。使用 AstroBox 对自己的手表侧载。禁止将含真实令牌的 RPK 上传公共仓库。
4. 真机检查圆屏布局、刷新、状态、退出、息屏重亮、手机断网恢复。第二阶段确认后才启用场景。

## 功耗约束与验收

- 无后台功能声明、无定时器、无 WebSocket、无自动重试、无 onShow 网络请求。
- 明确点击刷新才发送一个聚合请求；成功结果在当前页面实例保留 60 秒，隐藏后忽略旧回调。系统接口无已确认的取消功能，隐藏时已经发出的请求可能仍会完成。
- 服务器探测仅由请求触发，不另起轮询；已有 Kuma 可承担连续监控。
- 72h 原始续航对照 + 72h 安装后测试，尽量保持亮度、AOD、运动、心率、通知条件一致。每日额外耗电 ≤1 个百分点是目标，非实测。检查网关访问计数，息屏、退出、重新亮屏都不应主动发请求。

## 测试

```sh
python3 -m unittest discover -s tests -v
```

后端测试使用本地 HTTP 与模拟上游，不触发真实设备。Vela 编译、布局、手机桥接及功耗尚未实测。

## 发布

开源仓库仅包含通用源码及示例配置。真实配置和签名私钥必须排除。下一步 P0 真机测试，通过后再接入真实 Kuma/NAS/Hermes 数据和通知。
