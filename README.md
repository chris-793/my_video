# 本地视频整理系统

一个简洁的本地视频管理页面，支持：

- 扫描指定目录下的视频文件（递归）
- 展示视频基础信息（名称、路径、大小、时长、分辨率）
- 一键提取关键帧（均匀时间点抽帧）并缓存展示
- 按视频名快速过滤

## 1. 安装依赖

```powershell
& 'C:\Users\NINGMEI\AppData\Local\Programs\Python\Python315\python.exe' -m pip install -r requirements.txt
```

## 2. 启动服务（后台，立即返回）

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start-server.ps1
```

## 3. 打开页面

浏览器访问：

```text
http://127.0.0.1:5050
```

## 4. 服务管理

```powershell
# 查看状态
powershell -ExecutionPolicy Bypass -File .\scripts\status-server.ps1

# 停止服务
powershell -ExecutionPolicy Bypass -File .\scripts\stop-server.ps1
```

## 使用说明

1. 在页面输入本地视频目录（例如 `D:\Videos`）
2. 点击“扫描视频”
3. 点击任意视频卡片上的“提取关键帧”
4. 关键帧会缓存在 `app/cache/frames/` 下，重复查看会直接复用缓存

## 备注

- 当前关键帧为“均匀时间点抽帧”，可覆盖大多数快速预览场景。
- 如需更精准的镜头切换检测（场景分割），可后续接入 PySceneDetect。
