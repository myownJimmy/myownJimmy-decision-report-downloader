# 微盘交付与企业微信提醒细节

## 微盘目录约定

- 默认共享空间：留空时自动检测机器人自己的共享空间（名字以"的共享空间"结尾且唯一命中）；机器人仅对自己的共享空间有写入权限。
- 默认文件夹：`品牌数据指标`，位于共享空间根目录下。
- 二者均可在配置中修改：`config_manager.py set wedrive.space "..."` / `set wedrive.folder "..."`。
- 文件夹不存在时，`deliver_report.py` 会在共享空间根目录自动创建；已存在则复用（按空间名 + 文件夹名匹配 path）。

## wecom-cli 关键命令（封装在 deliver_report.py 内）

```bash
# 列出共享空间（拿 space_id）
wecom-cli disk files search --json '{"search_type":"space","limit":100}'

# 查找文件夹
wecom-cli disk files search --json '{"keywords":["品牌数据指标"],"search_type":"folder","limit":50}'

# 创建文件夹（folder_id 传 space_id）
wecom-cli disk folders create --json '{"folder_id":"<space_id>","folder_name":"品牌数据指标"}'

# 上传文件（本地路径方式）
wecom-cli disk files upload --json '{"folder_id":"<folder_id>","file_path":"/abs/path.xlsx","file_name":"品牌销售出货总表.xlsx"}'
```

注意：
- `wecom-cli` 输出可能带 non-JSON 前导文本，`deliver_report.py` 从第一个 `{` 开始解析。
- `folder_id` 可传文件夹 id 或共享空间 id；本技能传 space_id 在根目录建/传。
- 上传用 `file_path` 方式即可，无需先走 media。
- `errcode` 非 0 或 850002 时按 wecom-unified 技能规则处理授权，不要绕过 CLI。

## 台账（保存地址记录）

路径：`~/.workbuddy/decision-report-downloader/download_ledger.jsonl`，每行一条 JSON：

```json
{
  "time": "2026-12-09 17:34:00",
  "report": "品牌销售出货总表",
  "date_mode": "custom",
  "date_start": "2026-12-01",
  "date_end": "2026-12-09",
  "saved": {
    "local": "<本机下载路径>/品牌销售出货总表.xlsx",
    "wedrive": "<机器人共享空间>/品牌数据指标/品牌销售出货总表.xlsx"
  }
}
```

- 追加写（append-only），用于回溯每次下载与保存位置。
- 用户问"上次报表存哪了"时，读取该文件最近若干行回答即可。

## 企业微信提醒（A2A 消息 Agent）

- 消息类操作必须走 A2A 消息 Agent（大圆），不要用 CLI 直接发消息。
- agent_id 在运行时从可用 Agent 列表获取（本环境曾为 `wecom-message-agent-10c5c530`，以运行时为准）。
- 调用方式：
  ```
  A2ASendMessage(agent_id=<运行时id>,
    message="请给当前用户发送一条提醒消息，内容为：<REMINDER文案>。")
  ```
- `message` 是给大圆的任务指令，不是转发原文；需包含"给当前用户"与目标文案。
- 若返回状态非终态（working/submitted/input-required 等），用 A2AGetTask 轮询到完成。
- `notify_wecom` 默认 `false`：不发送提醒、不找用户确认，下载并保存到微盘后流程即结束，仅在对话里报告结果。只有显式设为 `true` 时才按上述方式发送。

## ID 与隐私约束

- 微盘 `space_id` / `folder_id` / `file_id` / `docid` 等仅内部流转，回复中用空间名、文件夹名、路径等可读信息。
- 不得在回复中回显账号密码；提醒文案也不含凭据。
