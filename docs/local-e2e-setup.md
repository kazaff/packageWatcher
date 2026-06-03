# PackageWatcher 本地端到端联调环境

> 无需真实摄像头和继电器，在 Windows 开发机上完整模拟产线环境。

## 架构

```
┌──────────────────────┐     RTSP      ┌──────────────────┐
│ ffmpeg (test pattern) │ ────────────►│  mediamtx (Docker)│
│ station-1 / station-2 │              │  port 8554        │
└──────────────────────┘              └────────┬─────────┘
                                              │ RTSP
┌──────────────────────┐              ┌───────▼──────────┐
│  Android 模拟器       │     HTTP     │  PackageWatcher   │
│  10.0.2.2:8888       │ ◄────────── │  FastAPI :8888    │
│  (LDPlayer / AVD)    │              │  (config.test)   │
└──────────────────────┘              └──────────────────┘
```

## 前置条件

| 组件        | 验证方式                              |
|------------|---------------------------------------|
| Docker     | `docker ps`                           |
| ffmpeg     | `ffmpeg -version`                     |
| Android SDK | `%LOCALAPPDATA%\Android\Sdk` 目录存在 |
| 模拟器     | LDPlayer 9 (推荐) 或 Android AVD      |

### 推荐：安装雷电模拟器 (LDPlayer 9)

国产模拟器比 AVD 启动更快（5-15s vs 30-120s）、运行更流畅、资源占用更低。

1. 从官网下载：[https://www.ldmnq.com](https://www.ldmnq.com)
2. 安装到默认路径（`D:\LDPlayer\LDPlayer9` 或 `C:\LDPlayer\LDPlayer9`）
3. 安装后无需额外配置，脚本会自动检测并使用

> **备选方案**：如不使用雷电，脚本会自动回退到 AVD。AVD 需在 Android Studio SDK Manager 中安装 `Intel x86_64 Atom System Image` 以启用硬件加速。
>
> Hyper-V 启用方法（管理员 PowerShell，执行后需重启）：
> ```powershell
> Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V-All
> ```

## 快速开始

### 一键启动所有服务

```powershell
.\scripts\start_e2e_env.ps1
```

脚本自动完成：
1. 启动 mediamtx Docker 容器（RTSP 服务器）
2. 启动 2 路 ffmpeg 测试流（station-1 / station-2）
3. 启动 FastAPI 后端（端口 8888）
4. 启动 Android 模拟器（雷电优先，AVD 回退）

### 构建并安装 APK

```powershell
.\scripts\build_and_install_apk.ps1
```

### 一键停止

```powershell
.\scripts\stop_e2e_env.ps1
```

---

## 手动启动（分步控制）

### 1. 启动 RTSP 服务器

```powershell
docker run -d --name pwatcher-rtsp -p 8554:8554 --restart unless-stopped bluenviron/mediamtx:latest
```

### 2. 推送测试视频流

```powershell
# station-1 —— 测试图案 + 时间戳叠加
cmd /c "start /B ffmpeg -re -f lavfi -i testsrc2=size=640x360:rate=15 -c:v libx264 -preset ultrafast -tune zerolatency -rtsp_transport tcp -f rtsp rtsp://localhost:8554/station-1 > NUL 2>&1"

# station-2 —— 不同频率音调便于区分
cmd /c "start /B ffmpeg -re -f lavfi -i testsrc2=size=640x360:rate=15 -c:v libx264 -preset ultrafast -tune zerolatency -rtsp_transport tcp -f rtsp rtsp://localhost:8554/station-2 > NUL 2>&1"
```

### 3. 启动后端

```powershell
$env:PW_CONFIG = "config.test.yaml"
uv run uvicorn package_watcher.server:app --host 0.0.0.0 --port 8888
```

验证：
```powershell
curl http://localhost:8888/api/stations
```

### 4. 启动 Android 模拟器

**方式 A：雷电模拟器（推荐）**

```powershell
# 启动雷电（也可直接双击桌面图标）
& "D:\LDPlayer\LDPlayer9\ldconsole.exe" launch --index 0

# 连接 ADB
adb connect 127.0.0.1:5555

# 验证
adb devices
```

**方式 B：AVD 模拟器（回退）**

```powershell
& "$env:LOCALAPPDATA\Android\Sdk\emulator\emulator.exe" -avd pwatcher-test -no-snapshot
```

首次启动较慢（1-2 分钟），后续会快很多。

---

## 验证全链路

### 服务端录制测试

```powershell
uv run python scripts/test_e2e.py
```

预期输出：
```
STATIONS: 200 ['station-1', 'station-2']
CHECK: 200 {'status': 'new', 'tracking_no': 'E2E003'}
START: 200 {'status': 'recording', 'tracking_no': 'E2E003'}
Recording 5s...
STOP:  200 {'status': 'done', ... 'size': 632972, 'duration_ms': 5029}
```

### Android App 联调

1. 模拟器已启动，APK 已安装
2. 在模拟器中打开 PackageWatcher App
3. StationSelectFragment 应从 `http://10.0.2.2:8888/api/stations` 加载站点列表
4. 点击站点进入 ScanFragment，输入运单号测试完整流程

> **10.0.2.2** 是 Android 模拟器访问宿主机 localhost 的特殊地址。雷电和 AVD 均支持此地址。

---

## 配置文件

`config.test.yaml` —— 本地测试专用：

```yaml
stations:
  station-1:
    camera_rtsp: rtsp://localhost:8554/station-1
    light_port: COM99          # 假串口，自动降级
    light_channel: 1
  station-2:
    camera_rtsp: rtsp://localhost:8554/station-2
    light_port: COM99
    light_channel: 2

output_dir: test_output/
database_path: test_data/trackings.db
```

后端通过 `PW_CONFIG` 环境变量切换配置：
```powershell
$env:PW_CONFIG = "config.test.yaml"   # 测试环境
Remove-Item Env:PW_CONFIG              # 切回默认 config.yaml
```

---

## 端口规划

| 端口   | 服务               |
|--------|-------------------|
| 8554   | mediamtx RTSP     |
| 8888   | PackageWatcher API |
| 5555   | LDPlayer ADB      |
| 5554   | AVD ADB           |

---

## 常见问题

**Q: 雷电模拟器启动后 ADB 连不上？**
A: 手动执行 `adb connect 127.0.0.1:5555`。多开情况下端口为 `5555 + index*2`（如第2个实例为 5557）。

**Q: 雷电模拟器中 App 连不到后端？**
A: 确认 `RetrofitClient.kt` 中 `BASE_URL` 为 `http://10.0.2.2:8888/`，雷电同样支持 `10.0.2.2` 指向宿主机。

**Q: 模拟器启动报错 "HAXM is not installed"**
A: 在 BIOS 中开启 Intel VT-x / AMD-V，或在 Windows 功能中启用 Hyper-V，然后在 Android Studio SDK Manager 中安装对应的加速镜像。或直接换用雷电模拟器。

**Q: ffmpeg 推流 10 秒后断开**
A: 确保 ffmpeg 命令中包含 `-rtsp_transport tcp`。如用 `cmd /c start /B` 启动，进程不会随终端关闭。

**Q: 后端报 500 Internal Server Error**
A: 检查 `config.test.yaml` 中的路径是否存在（`test_output/`、`test_data/`），数据库文件是否损坏（删除 `test_data/trackings.db` 重试）。

**Q: 如何切换回 AVD？**
A: 关闭雷电模拟器即可，脚本检测不到 `ldconsole.exe` 会自动回退到 AVD。
