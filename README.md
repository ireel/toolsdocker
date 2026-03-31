# Docker MCP Terminal Server

这是一个可直接容器化运行的 MCP 服务项目，当前使用 SSE 传输模式。

兼容两套常见路径：

- 根路径模式：`/sse` 和 `/messages/`
- 带前缀模式：`/mcp/sse` 和 `/mcp/messages/`
- 健康检查端点：`/healthz`

MCP 里只提供两个工具：

- `terminal`：在受限工作目录内执行命令
- `liveness_check`：返回服务存活与运行时信息

## 目录结构

```text
.
|- Dockerfile
|- docker-compose.yml
|- requirements.txt
|- src/
|  |- mcp_terminal_server/
|     |- __init__.py
|     |- app.py
|- skills-assets/
|  |- README.md
|  |- scripts/
|  |  |- README.md
|  |- static/
|     |- README.md
|- workspace/
   |- README.md
```

`skills-assets/` 用来存放 skill 依赖的脚本和静态资源。按要求，项目中不包含任何 `skill.md`，你可以把 `skill.md` 放在容器外部，再引用这里的脚本或静态文件。

## 快速启动

```bash
docker compose up --build
```

启动后：

- MCP SSE 地址：

  - `http://localhost:8000/sse`
  - `http://localhost:8000/mcp/sse`

- MCP messages 地址：

  - `http://localhost:8000/messages/`

  - `http://localhost:8000/mcp/messages/`

- HTTP 健康检查：`http://localhost:8000/healthz`

## 目录约定

- 容器内命令执行根目录：`/workspace`
- skill 资源目录：`/opt/skills-assets`

默认 `docker-compose.yml` 已做映射：

- `./workspace -> /workspace`
- `./skills-assets -> /opt/skills-assets` （存放skill脚本和静态资源的目录）

## `terminal` 工具行为

`terminal` 工具支持以下输入：

- `command`：要执行的命令
- `cwd`：相对 `/workspace` 的子目录，默认为 `.`
- `timeout_seconds`：单次执行超时，默认 30 秒
- `shell`：`bash`、`sh`、`powershell`、`cmd` 之一，默认 `bash`

返回内容包含：

- 退出码
- 标准输出
- 标准错误
- 实际工作目录
- 是否超时
- 是否被截断

为了避免越界，`cwd` 只能落在 `/workspace` 内。

## 与外部 `skill.md` 配合

可以在外部 `skill.md` 中直接引用：

- `/opt/skills-assets/scripts/...`
- `/opt/skills-assets/static/...`

如果你的运行环境不是直接在容器内读取这些路径，也可以继续使用宿主机路径：

- `./skills-assets/scripts/...`
- `./skills-assets/static/...`
